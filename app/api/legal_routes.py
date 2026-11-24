from __future__ import annotations

import asyncio
import hashlib
import logging
import re
from datetime import date
from app.legal_registry_database import registry_records_batch, RegistryUnavailable
from app.services.legal_registry import registry_view, STATUS_LABELS
from typing import Any, Literal
from urllib.parse import urlparse, urlencode

from fastapi import APIRouter, HTTPException, Request, Query, Form, Depends
from app.api.dependencies import optional_user, verify_csrf
from app.rate_limit import limiter
from app.services.legal_browser import SearchFilters, LegalBrowserBackendError
from app.services.source_currency import currency_note, format_citation, sector_matches
from app.services.document_structure import (
    SECTION_WINDOW_MAX,
    SECTION_WINDOW_STEP,
    document_sections,
    reader_sections,
)
from app.services.source_quality import assess_source_quality
from app.services.body_search import BodySearchUnavailable
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.templating import Jinja2Templates
from app.paths import APP_ROOT

from app.config import get_settings


router = APIRouter()
templates = Jinja2Templates(directory=APP_ROOT / "templates")
browser: Any | None = None


def _get_browser() -> Any:
    global browser
    if browser is None:
        from app.services.legal_browser import LegalBrowser

        browser = LegalBrowser.from_settings(get_settings())
    return browser


def _safe_source_url(value: str) -> str | None:
    parsed = urlparse((value or "").strip())
    if parsed.scheme in {"http", "https"} and parsed.netloc:
        return value.strip()
    return None


def _legal_unavailable(request, message, *, query="", body_missing=False, reader=False):
    params = dict(request.query_params)
    retry_url = request.url.path + ("?" + urlencode(params) if params else "")
    return templates.TemplateResponse(
        request, "legal_data_unavailable.html",
        {"message": message, "query": query, "body_missing": body_missing,
         "reader": reader, "retry_url": retry_url,
         "workspace_url": "/workspaces" + ("?" + urlencode({"question": query}) if query else ""),
         "metadata_url": "/search" + ("?" + urlencode({"q": query}) if query else "")},
        status_code=503, headers={"Cache-Control": "no-store"},
    )


def _registry_day(value):
    day = value or date.today().isoformat()
    try:
        if date.fromisoformat(day).isoformat() != day:
            raise ValueError()
    except ValueError:
        raise HTTPException(422, "invalid_as_of_date") from None
    return day


async def _registry_context(numbers, day):
    numbers = list(dict.fromkeys(number for number in numbers if number.strip()))
    results, error = {}, None
    try:
        rows = await asyncio.wait_for(registry_records_batch(numbers), timeout=3)
        results = {number: registry_view(number, day, rows) for number in numbers}
    except (RegistryUnavailable, TimeoutError, ValueError) as exc:
        logging.getLogger(__name__).warning("legal_registry_lookup_failed: %s", type(exc).__name__, extra={"error_type": type(exc).__name__})
        error = "Không đọc được registry hoặc lịch sử vượt giới hạn. Chưa thể đối chiếu hiệu lực; nội dung văn bản vẫn đọc được."
    return {"registry_results": results, "registry_error": error, "as_of": day, "status_labels": STATUS_LABELS}


def _serialize_search_result(item: Any, *, scope: str) -> dict[str, Any]:
    is_mapping = isinstance(item, dict)
    get_val = (lambda key, default="": item.get(key, default)) if is_mapping else (
        lambda key, default="": getattr(item, key, default)
    )
    snippet = ""
    if scope == "body":
        raw_snippet = get_val("snippet", "")
        if raw_snippet:
            snippet = str(raw_snippet)
        else:
            parts = get_val("snippet_parts", []) or []
            snippet = "".join(
                str(part.get("text", "") if isinstance(part, dict) else getattr(part, "text", ""))
                for part in parts
            )
    return {
        "document_id": int(get_val("document_id", 0)),
        "document_number": str(get_val("document_number", "") or ""),
        "title": str(get_val("title", "") or ""),
        "legal_type": str(get_val("legal_type", "") or ""),
        "issuing_authority": str(get_val("issuing_authority", "") or ""),
        "issuance_date": str(get_val("issuance_date", "") or ""),
        "section_id": str(get_val("section_id", "") or "") if scope == "body" else "",
        "section_title": str(get_val("section_title", "") or "") if scope == "body" else "",
        "snippet": snippet,
    }


def _build_pin_evidence(
    document_id: int,
    document: Any,
    section: dict[str, Any],
    excerpt_text: str,
    *,
    note: str,
    window_index: int | None = None,
    window_start: int = 0,
) -> dict[str, Any]:
    metadata = document.metadata
    section_id = section["id"]
    if window_index is not None:
        citation = f"{metadata.document_number} · {section['title']} · đoạn {window_index}"
        digest_seed = f"{document_id}:{section_id}:{window_start}:{excerpt_text}"
    else:
        citation = f"{metadata.document_number} · {section['title']}"
        digest_seed = f"{document_id}:{section_id}:{excerpt_text}"
    return {
        "evidence_id": hashlib.sha256(digest_seed.encode()).hexdigest()[:24],
        "document_id": document_id,
        "document_number": metadata.document_number,
        "title": metadata.title,
        "citation": citation,
        "source_url": _safe_source_url(metadata.source_url),
        "original": excerpt_text,
        "excerpt": excerpt_text,
        "note": note.strip(),
        "trace_id": f"document-{document_id}",
        "source_kind": "legal_evidence",
        "introduced_by_claim": "",
        "section_id": section_id,
    }


@router.get("/api/legal/search")
@limiter.limit(get_settings().SESSION_RATE_LIMIT)
async def api_legal_search(
    request: Request,
    q: str = Query("", max_length=200),
    scope: Literal["metadata", "body"] = "metadata",
    limit: int = Query(8, ge=1, le=20),
):
    query = q.strip()[:200]
    current = _get_browser()
    body_available = (
        bool(await asyncio.to_thread(current.body_coverage))
        if hasattr(current, "body_coverage")
        else False
    )
    if not query:
        return JSONResponse(
            {
                "query": "",
                "scope": scope,
                "body_available": body_available,
                "results": [],
            },
            headers={"Cache-Control": "no-store"},
        )
    try:
        if scope == "body":
            raw_results = await asyncio.to_thread(
                current.search_body, query, filters=SearchFilters(), limit=limit, offset=0
            )
        else:
            raw_results = await asyncio.to_thread(current.search, query, limit)
    except BodySearchUnavailable:
        return JSONResponse(
            {"detail": "body_search_unavailable"},
            status_code=503,
            headers={"Cache-Control": "no-store"},
        )
    except LegalBrowserBackendError:
        return JSONResponse(
            {"detail": "legal_backend_unavailable"},
            status_code=503,
            headers={"Cache-Control": "no-store"},
        )
    serialized = [_serialize_search_result(item, scope=scope) for item in list(raw_results)[:limit]]
    return JSONResponse(
        {
            "query": query,
            "scope": scope,
            "body_available": body_available,
            "results": serialized,
        },
        headers={"Cache-Control": "no-store"},
    )


@router.get("/search", response_class=HTMLResponse)
async def legal_search(request: Request, q: str = "", legal_type: str = Query("", max_length=100),
                       authority: str = Query("", max_length=200), issued_from: str = "", issued_to: str = "", sort: str = "default",
                       scope: Literal["metadata", "body"] = "metadata", offset: int = Query(0, ge=0, le=1000),
                       as_of: str = Query("", max_length=10), sector: str = Query("", max_length=100),
                       workspace_id: str = Query("", max_length=100)):
    day = _registry_day(as_of)
    query = q.strip()[:200]
    raw_ws = workspace_id.strip()
    active_workspace_id = raw_ws if re.fullmatch(r"[A-Za-z0-9-]{1,100}", raw_ws) else ""
    try:
        filters = SearchFilters(legal_type.strip(), authority.strip(), issued_from, issued_to, sort, sector.strip())
    except ValueError:
        raise HTTPException(422, "Bộ lọc ngày hoặc thứ tự không hợp lệ.") from None
    current = _get_browser()
    coverage = await asyncio.to_thread(current.body_coverage) if hasattr(current, "body_coverage") else None
    next_page = previous_page = None
    try:
        if scope == "body":
            results = await asyncio.to_thread(current.search_body, query, filters=filters, limit=21, offset=offset)
            params = dict(request.query_params)
            if len(results) > 20 and offset < 1000:
                params["offset"] = str(min(offset + 20, 1000))
                next_page = "/search?" + urlencode(params)
            if offset:
                params["offset"] = str(max(0, offset - 20))
                previous_page = "/search?" + urlencode(params)
            results = results[:20]
        else:
            results = await asyncio.to_thread(current.search, query, 21, **({"filters": filters} if filters.active else {}), **({"offset": offset} if offset else {}))
            params = dict(request.query_params)
            if len(results) > 20 and offset < 1000:
                params["offset"] = str(min(offset + 20, 1000))
                next_page = "/search?" + urlencode(params)
            if offset:
                params["offset"] = str(max(0, offset - 20))
                previous_page = "/search?" + urlencode(params)
            results = [item for item in results if not filters.sector or sector_matches(getattr(item, "legal_sectors", ""), filters.sector)][:20]
    except BodySearchUnavailable:
        return _legal_unavailable(request, "Chưa truy cập được chỉ mục toàn văn trong môi trường này.", query=query, body_missing=True)
    except LegalBrowserBackendError:
        return _legal_unavailable(request, "Kho văn bản hiện chưa kết nối được. Chưa thể trả kết quả tra cứu từ kho này.", query=query)
    from app.api.workspace_routes import _workspace_page
    return _workspace_page(
        request,
        "legal_search.html",
        {"query": query, "results": results, "filters": filters, "scope": scope, "body_coverage": coverage,
         "next_page": next_page, "previous_page": previous_page, "as_of_query": as_of,
         "active_workspace_id": active_workspace_id,
         "currency_note": currency_note, "format_citation": format_citation,
         **await _registry_context([result["document_number"] if scope == "body" else result.document_number for result in results], day)},
    )


@router.get("/documents/{document_id}", response_class=HTMLResponse)
async def legal_document(request: Request, document_id: int, as_of: str = Query("", max_length=10)):
    day = _registry_day(as_of)
    if document_id < 0:
        raise HTTPException(status_code=404, detail="Document not found")
    try:
        document = await asyncio.to_thread(_get_browser().get_document, document_id)
    except LegalBrowserBackendError:
        return _legal_unavailable(request, "Chưa tải được văn bản từ kho dữ liệu.", reader=True)
    if document is None:
        raise HTTPException(status_code=404, detail="Document not found")
    from app.api.workspace_routes import _workspace_page
    return _workspace_page(
        request,
        "legal_document.html",
        {
            "document": document,
            "sections": reader_sections(document.content),
            "source_quality": assess_source_quality(document.content),
            "source_url": _safe_source_url(document.metadata.source_url),
            **await _registry_context([document.metadata.document_number], day),
        },
    )


@router.post("/documents/{document_id}/sections/{section_id}/pin")
@limiter.limit(get_settings().SESSION_RATE_LIMIT)
async def pin_document_section(
    request: Request, document_id: int, section_id: str,
    workspace_id: str = Form(..., max_length=100), note: str = Form("", max_length=500),
    window_start: int = Form(0, ge=0),
    _csrf: str = Depends(verify_csrf), current_user=Depends(optional_user),
):
    from app.api import workspace_routes as workspaces
    _, client_id, user_id = await workspaces._owned_workspace(request, workspace_id, current_user)
    try:
        document = await asyncio.to_thread(_get_browser().get_document, document_id)
    except LegalBrowserBackendError:
        raise HTTPException(503, "Không đọc được văn bản nguồn.") from None
    section = (
        next(
            (
                item
                for item in (
                    *reader_sections(document.content),
                    *document_sections(document.content),
                )
                if item["id"] == section_id
            ),
            None,
        )
        if document
        else None
    )
    if section is None:
        raise HTTPException(404, "Section not found")
    full_text = section["text"]
    if len(full_text) <= SECTION_WINDOW_MAX and window_start > 0:
        raise HTTPException(422, "window_out_of_range")
    if window_start >= len(full_text) or (
        len(full_text) > SECTION_WINDOW_MAX and window_start % SECTION_WINDOW_STEP != 0
    ):
        raise HTTPException(422, "window_out_of_range")
    is_windowed = len(full_text) > SECTION_WINDOW_MAX or window_start > 0
    excerpt_text = (
        full_text[window_start : window_start + SECTION_WINDOW_MAX]
        if is_windowed
        else full_text
    )
    if not excerpt_text.strip():
        raise HTTPException(422, "empty_section_window")
    window_index = (window_start // SECTION_WINDOW_STEP) + 1 if len(full_text) > SECTION_WINDOW_MAX else None
    evidence = _build_pin_evidence(
        document_id,
        document,
        section,
        excerpt_text,
        note=note,
        window_index=window_index,
        window_start=window_start,
    )
    if not await workspaces.pin_workspace_evidence(workspace_id, evidence, client_id, user_id=user_id):
        raise HTTPException(409, "duplicate_or_workspace_limit")
    return {"status": "pinned"}


@router.post("/documents/{document_id}/pin")
@limiter.limit(get_settings().SESSION_RATE_LIMIT)
async def pin_document_directly(
    request: Request,
    document_id: int,
    workspace_id: str = Form(..., max_length=100),
    note: str = Form("", max_length=500),
    section_id: str = Form("", max_length=100),
    _csrf: str = Depends(verify_csrf),
    current_user=Depends(optional_user),
):
    from app.api import workspace_routes as workspaces

    _, client_id, user_id = await workspaces._owned_workspace(
        request, workspace_id, current_user
    )
    if document_id < 0:
        raise HTTPException(status_code=404, detail="Document not found")
    try:
        document = await asyncio.to_thread(_get_browser().get_document, document_id)
    except LegalBrowserBackendError:
        raise HTTPException(503, "Không đọc được văn bản nguồn.") from None
    if document is None:
        raise HTTPException(status_code=404, detail="Document not found")

    readers = reader_sections(document.content)
    all_sections = [*readers, *document_sections(document.content)]
    target_section_id = section_id.strip()
    chosen = (
        next((item for item in all_sections if item["id"] == target_section_id), None)
        if target_section_id
        else None
    )
    if chosen is None:
        chosen = next((item for item in readers if (item.get("text") or "").strip()), None)
    if chosen is None:
        chosen = {
            "id": "section-1",
            "title": document.metadata.title,
            "text": (document.content or "").strip(),
        }

    metadata = document.metadata
    excerpt_text = (chosen.get("text") or "").strip()[:SECTION_WINDOW_MAX].strip()
    if not excerpt_text:
        excerpt_text = f"{metadata.document_number} — {metadata.title}".strip()

    evidence = _build_pin_evidence(
        document_id,
        document,
        chosen,
        excerpt_text,
        note=note,
    )
    if not await workspaces.pin_workspace_evidence(
        workspace_id, evidence, client_id, user_id=user_id
    ):
        raise HTTPException(409, "duplicate_or_workspace_limit")
    return {
        "status": "pinned",
        "evidence_id": evidence["evidence_id"],
        "citation": evidence["citation"],
    }


@router.get("/privacy", response_class=HTMLResponse)
async def privacy_page(request: Request):
    return templates.TemplateResponse(request, "privacy.html", {})


@router.get("/terms", response_class=HTMLResponse)
async def terms_page(request: Request):
    return templates.TemplateResponse(request, "terms.html", {})
