"""Bounded reads from approved public origins and explicit excerpt pinning."""

import asyncio
import re
import uuid
from datetime import datetime, timezone
from typing import Literal
from fastapi import APIRouter, Depends, Form, HTTPException, Request
from fastapi.responses import JSONResponse, RedirectResponse
from app.api.dependencies import optional_user, verify_csrf
from app.api.workspace_routes import _owned_workspace, _validate_id, _workspace_page
from app.config import get_settings
from app.rate_limit import limiter
from app.research_database import save_workspace_analysis, pin_workspace_evidence, update_evidence_review
from app.services.provider_runtime import capture_provider_usage, current_provider_calls
from app.services.trusted_source_reader import (
    read_source,
    official_evidence_id,
    validate_source_url,
    reconcile_sources,
    SourceReadError,
)

router = APIRouter()


@router.get('/workspaces/{workspace_id}/sources/{analysis_id}')
@limiter.limit(get_settings().SESSION_RATE_LIMIT)
async def saved_source_reader(request: Request, workspace_id: str, analysis_id: str,
                              current_user=Depends(optional_user)):
    _validate_id(analysis_id, 'analysis')
    workspace, _, _ = await _owned_workspace(request, workspace_id, current_user)
    analysis = next((item for item in workspace.get('analyses', [])
                     if item.get('analysis_id') == analysis_id and item.get('kind') == 'trusted_sources'), None)
    if analysis is None:
        raise HTTPException(404, 'source_not_found')
    return _workspace_page(request, 'source_reader.html', {
        'workspace': workspace, 'analysis': analysis, 'workspace_user': current_user})


@router.post('/workspaces/{workspace_id}/evidence/{evidence_id}/review')
@limiter.limit(get_settings().SESSION_RATE_LIMIT)
async def evidence_review(request: Request, workspace_id: str, evidence_id: str,
                          status: Literal['to_check', 'text_checked', 'follow_up'] = Form(...),
                          revision: int = Form(..., ge=0), note: str = Form('', max_length=2000),
                          _csrf: str = Depends(verify_csrf), current_user=Depends(optional_user)):
    _validate_id(evidence_id, 'evidence')
    workspace, client_id, user_id = await _owned_workspace(request, workspace_id, current_user)
    evidence = next((item for item in workspace.get('evidence', []) if item.get('evidence_id') == evidence_id), None)
    if evidence is None:
        raise HTTPException(404, 'evidence_not_found')
    previous = evidence.get('review') or {}
    if previous.get('version', 0) != revision:
        raise HTTPException(409, 'evidence_changed_reload')
    event = {'status': status, 'note': note.strip(), 'version': revision + 1,
             'reviewed_at': datetime.now(timezone.utc).isoformat(), 'reviewer_id': user_id or client_id}
    review = {**event, 'history': [*(previous.get('history') or [])[-9:], event]}
    if not await update_evidence_review(workspace_id, evidence_id, review, client_id,
                                        user_id=user_id, expected_version=revision):
        raise HTTPException(409, 'evidence_changed_reload')
    return RedirectResponse(f'/workspaces/{workspace_id}#evidence-{evidence_id}', status_code=303,
                            headers={'Cache-Control': 'no-store'})


@router.post("/workspaces/{workspace_id}/analyses/sources")
@limiter.limit(get_settings().OFFICIAL_WEB_RESEARCH_RATE_LIMIT)
@capture_provider_usage
async def source_read(
    request: Request,
    workspace_id: str,
    urls: str = Form(..., max_length=6000),
    page_start: int = Form(1, ge=1, le=200),
    use_ocr: bool = Form(False),
    page_limit: int = Form(5, ge=1, le=5),
    _csrf: str = Depends(verify_csrf),
    current_user=Depends(optional_user),
):
    _workspace, client_id, user_id = await _owned_workspace(
        request, workspace_id, current_user
    )
    selected = list(
        dict.fromkeys(line.strip() for line in urls.splitlines() if line.strip())
    )
    try:
        if not 1 <= len(selected) <= 3:
            raise ValueError("source_scope_invalid")
        for url in selected:
            validate_source_url(url)
    except ValueError as error:
        raise HTTPException(422, detail="source_scope_invalid") from error

    async def one(url):
        try:
            return await read_source(url, page_start=page_start, use_ocr=use_ocr, page_limit=page_limit), None
        except SourceReadError as error:
            detail = {"url": url, "kind": error.kind}
            if getattr(error, 'transport_kind', None):
                detail['transport_kind'] = error.transport_kind
            if getattr(error, 'transport_cause', None):
                detail['transport_cause'] = error.transport_cause
            return None, detail

    outcomes = await asyncio.gather(*(one(url) for url in selected))
    sources = [source for source, error in outcomes if source]
    errors = [error for source, error in outcomes if error]
    readable = sum(bool(source.get('text','').strip()) for source in sources)
    analysis = {
        "analysis_id": str(uuid.uuid4()),
        "kind": "trusted_sources",
        "status": ("metadata_only" if sources and not readable else
                   "ok" if not errors else "partial" if sources else "source_error"),
        "result": {
            **reconcile_sources(sources),
            "errors": errors,
            "coverage": {
                "requested": len(selected),
                "retrieved": len(sources),
                "failed": len(errors),
                "readable": readable,
                "metadata_only": len(sources) - readable,
            },
        },
        "provider": "approved_public_document",
        "model": None,
        "provider_calls": current_provider_calls() or [],
    }
    if not await save_workspace_analysis(
        workspace_id, analysis, client_id, user_id=user_id
    ):
        raise HTTPException(409, detail="workspace_changed")
    return JSONResponse(
        analysis,
        status_code=200 if sources else 502,
        headers={"Cache-Control": "no-store"},
    )


def _select_best_source_excerpt(
    text: str, question: str = "", max_chars: int = 2800
) -> str:
    """Select the highest-relevance exact substring (<= max_chars) of text."""
    if not text or not text.strip():
        return ""
    spans: list[tuple[int, int]] = [
        (m.start(), m.end())
        for m in re.finditer(r"[^\r\n]+(?:\r?\n[^\r\n]+)*", text)
        if text[m.start() : m.end()].strip()
    ]
    if not spans:
        return ""
    if len(spans) == 1 and spans[0][1] - spans[0][0] > max_chars:
        s0, e0 = spans[0]
        spans = []
        pos = s0
        while pos < e0:
            end = min(e0, pos + max_chars)
            if end < e0:
                ws = text.rfind(" ", pos + max_chars // 2, end)
                if ws > pos:
                    end = ws
            spans.append((pos, end))
            pos = end + 1 if end < e0 and text[end : end + 1] == " " else end
            if pos <= s0:
                break

    from app.services.legal_topic_terms import fold_topic_text, local_rescue_terms

    terms = set(local_rescue_terms(question, limit=30))
    for word in fold_topic_text(question).split():
        if len(word) >= 2:
            terms.add(word)

    best_idx = 0
    best_score = (-1, -1, 0)
    for idx, (s, e) in enumerate(spans):
        snippet = text[s:e]
        folded = fold_topic_text(snippet)
        hits = sum(1 for t in terms if t in folded) if terms else 0
        non_trivial = 1 if len(snippet.strip()) >= 60 else 0
        score = (hits, non_trivial, -idx)
        if score > best_score:
            best_score = score
            best_idx = idx

    start, end = spans[best_idx]
    while best_idx + 1 < len(spans):
        next_end = spans[best_idx + 1][1]
        if next_end - start <= max_chars and (end - start) < 1200:
            best_idx += 1
            end = next_end
        else:
            break

    if end - start > max_chars:
        cut = text.rfind(" ", start + max_chars // 2, start + max_chars)
        end = cut if cut > start else start + max_chars
    selected = text[start:end].strip()
    return selected


def _resolve_trusted_source(
    workspace: dict,
    workspace_id: str,
    analysis_id: str,
    source_index: int,
    client_id: str,
    user_id: str | None,
) -> dict:
    analysis = next(
        (
            a
            for a in workspace.get("analyses", [])
            if a.get("analysis_id") == analysis_id
            and a.get("kind") == "trusted_sources"
        ),
        None,
    )
    sources = (analysis or {}).get("result", {}).get("sources", [])
    if source_index >= len(sources):
        raise HTTPException(404, detail="source_not_found")
    source = sources[source_index]
    if analysis.get("research_mode") == "free_web_research":
        from app.services.free_web_research import _snapshot

        owner_scope = f"user:{user_id}" if user_id else f"client:{client_id}"
        validated = _snapshot(
            source, str(source.get("url") or ""), workspace_id=workspace_id,
            owner_scope=owner_scope, question="",
        )
        if validated is None or any(
            source.get(key) != validated.get(key)
            for key in ("snapshot_key", "snapshot_scope_sha256")
        ):
            raise HTTPException(422, detail="source_snapshot_invalid")
    return source


def _build_official_evidence(source: dict, analysis_id: str, quote: str) -> dict:
    return {
        "evidence_id": official_evidence_id(source, quote),
        "trace_id": analysis_id,
        "session_id": None,
        "source_kind": "official_web",
        "source_url": source["url"],
        "title": source["title"],
        "citation": source.get("document_number") or source["title"],
        "document_number": source.get("document_number"),
        "issued_date": source.get("issued_date"),
        "reported_effective_from": source.get("reported_effective_from"),
        "excerpt": quote,
        "original": quote,
        "source_sha256": source["sha256"],
        "retrieved_at": source["retrieved_at"],
        "introduced_by_claim": "",
        "legal_effect_status": "unverified",
        "attachment_url": source.get("attachment_url"),
        "document_sha256": source.get("document_sha256"),
        "extraction_method": source.get("method"),
        "page_numbers": [page["page"] for page in source.get("pages", []) if quote in page["text"]],
        "page_window": [source.get("page_start"), source.get("page_end")],
    }


@router.post("/workspaces/{workspace_id}/sources/pin")
@limiter.limit(get_settings().SESSION_RATE_LIMIT)
async def pin_source(
    request: Request,
    workspace_id: str,
    analysis_id: str = Form(..., max_length=100),
    source_index: int = Form(..., ge=0, le=2),
    quote: str = Form(..., min_length=1, max_length=3000),
    _csrf: str = Depends(verify_csrf),
    current_user=Depends(optional_user),
):
    workspace, client_id, user_id = await _owned_workspace(
        request, workspace_id, current_user
    )
    source = _resolve_trusted_source(
        workspace, workspace_id, analysis_id, source_index, client_id, user_id
    )
    if quote not in source["text"]:
        # HTML form submission normalizes newlines. Recover the exact saved
        # substring; do not normalize spaces, punctuation, or evidence identity.
        parts = re.split(r"\r\n|\r|\n", quote)
        pattern = r"(?:\r\n|\r|\n)".join(re.escape(part) for part in parts)
        match = re.search(pattern, source["text"])
        if match is None:
            raise HTTPException(422, detail="quote_not_in_source")
        quote = match.group(0)
    if not quote.strip() or len(quote) > 3000:
        raise HTTPException(422, detail="quote_not_in_source")
    evidence = _build_official_evidence(source, analysis_id, quote)
    if not await pin_workspace_evidence(
        workspace_id, evidence, client_id, user_id=user_id
    ):
        raise HTTPException(409, detail="evidence_already_pinned_or_workspace_changed")
    return JSONResponse(
        {"status": "ok", "evidence_id": evidence["evidence_id"]},
        headers={"Cache-Control": "no-store"},
    )


@router.post("/workspaces/{workspace_id}/sources/pin-auto")
@limiter.limit(get_settings().SESSION_RATE_LIMIT)
async def pin_source_auto(
    request: Request,
    workspace_id: str,
    analysis_id: str = Form(..., max_length=100),
    source_index: int = Form(..., ge=0, le=2),
    question: str = Form("", max_length=2000),
    _csrf: str = Depends(verify_csrf),
    current_user=Depends(optional_user),
):
    workspace, client_id, user_id = await _owned_workspace(
        request, workspace_id, current_user
    )
    source = _resolve_trusted_source(
        workspace, workspace_id, analysis_id, source_index, client_id, user_id
    )
    if len(workspace.get("evidence") or []) >= 100:
        raise HTTPException(409, detail="evidence_already_pinned_or_workspace_changed")
    quote = _select_best_source_excerpt(str(source.get("text") or ""), question)
    if not quote:
        raise HTTPException(422, detail="quote_not_in_source")
    evidence = _build_official_evidence(source, analysis_id, quote)
    inserted = await pin_workspace_evidence(
        workspace_id, evidence, client_id, user_id=user_id
    )
    return JSONResponse(
        {
            "status": "pinned",
            "evidence_id": evidence["evidence_id"],
            "citation": evidence["citation"],
            "already_pinned": not inserted,
        },
        headers={"Cache-Control": "no-store"},
    )
