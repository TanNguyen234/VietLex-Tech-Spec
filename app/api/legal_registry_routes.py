from datetime import date
import asyncio
import logging
from fastapi import APIRouter, Depends, Form, HTTPException, Query, Request
from fastapi.responses import RedirectResponse
from app.api.dependencies import optional_user, require_admin, verify_csrf
from app.api.routes import _admin_response
from app.api.legal_routes import templates
from app.api.workspace_routes import _owned_workspace, _validate_id
from app.config import get_settings
from app.rate_limit import limiter
from app.legal_registry_database import (
    registry_records,
    publish_review,
    withdraw_review,
    RegistryUnavailable,
)
from app.services.legal_effect import _normalize
from app.services.legal_registry import publication_record, registry_view, STATUS_LABELS

router = APIRouter()
logger = logging.getLogger(__name__)
settings = get_settings()


async def _find_corpus_matches(document_number: str, *, limit: int = 3) -> list[dict]:
    clean = " ".join(str(document_number or "").split())[:100]
    if not clean:
        return []
    try:
        from app.api.legal_routes import _get_browser, _safe_source_url

        browser = _get_browser()
        if browser is None:
            return []
        raw_hits = await asyncio.to_thread(browser.search, clean, limit=8)
    except Exception as error:
        logger.warning(
            "legal_registry_corpus_lookup_failed",
            extra={"error_type": type(error).__name__},
        )
        return []
    target_norm = _normalize(clean)
    exact: list[dict] = []
    other: list[dict] = []
    for item in raw_hits or ():
        doc_id = getattr(item, "document_id", None)
        num = str(getattr(item, "document_number", "") or "")
        if doc_id is None:
            continue
        row = {
            "document_id": doc_id,
            "document_number": num,
            "title": str(getattr(item, "title", "") or ""),
            "legal_type": str(getattr(item, "legal_type", "") or ""),
            "issuing_authority": str(getattr(item, "issuing_authority", "") or ""),
            "issuance_date": str(getattr(item, "issuance_date", "") or ""),
            "source_url": _safe_source_url(str(getattr(item, "source_url", "") or "")),
        }
        if _normalize(num) == target_norm:
            exact.append(row)
        else:
            other.append(row)
    return (exact or other)[:limit]


@router.get("/legal-status")
@limiter.limit(settings.SESSION_RATE_LIMIT)
async def legal_status(
    request: Request, document_number: str = Query("", max_length=100), as_of: str = ""
):
    day = as_of or date.today().isoformat()
    try:
        if date.fromisoformat(day).isoformat() != day:
            raise ValueError()
    except ValueError:
        raise HTTPException(422, "invalid_as_of_date") from None
    result = None
    error = None
    code = 200
    corpus_matches: list[dict] = []
    if document_number.strip():
        corpus_matches = await _find_corpus_matches(document_number)
        try:
            result = registry_view(
                document_number, day, await registry_records(document_number)
            )
        except (RegistryUnavailable, ValueError):
            error = "Không kết nối hoặc không thể đọc đầy đủ registry. Chưa thể kết luận tình trạng văn bản; hãy thử lại sau."
            code = 503
    return templates.TemplateResponse(
        request,
        "legal_status.html",
        {
            "document_number": document_number,
            "as_of": day,
            "result": result,
            "error": error,
            "status_labels": STATUS_LABELS,
            "corpus_matches": corpus_matches,
        },
        status_code=code,
        headers={"Cache-Control": "no-store"},
    )


@router.get("/admin/legal-registry")
@limiter.limit(settings.SESSION_RATE_LIMIT)
async def registry_admin(
    request: Request,
    workspace_id: str = Query("", max_length=100),
    skip: int = Query(0, ge=0, le=10000),
    current_user=Depends(optional_user),
    admin=Depends(require_admin),
):
    try:
        rows = await registry_records(skip=skip)
    except RegistryUnavailable:
        raise HTTPException(503, "legal_registry_unavailable") from None
    existing_registry_ids = {
        str(item.get("_id") or item.get("review_id") or "")
        for item in rows
    }
    pending = []
    if workspace_id:
        workspace, _, _ = await _owned_workspace(request, workspace_id, current_user)
        ws_title = str(workspace.get("title") or workspace_id)
        pending = [
            {**row, "workspace_id": workspace_id, "workspace_title": ws_title}
            for row in workspace.get("analyses", [])
            if row.get("kind") == "legal_effect_review"
        ]
    else:
        from pymongo.errors import PyMongoError
        import app.database as database_mod
        from app.research_database import list_workspaces

        motor_client = getattr(database_mod.db, "client", None)
        get_loop = getattr(motor_client, "get_io_loop", None)
        io_loop = get_loop() if callable(get_loop) else None
        loop_closed = bool(io_loop is not None and getattr(io_loop, "is_closed", lambda: False)())
        if database_mod.db is not None and not loop_closed:
            client_id = getattr(request.state, "client_id", "legacy")
            admin_user_id = str(admin.get("_id") or "") or None
            try:
                workspaces_list = await list_workspaces(
                    client_id,
                    user_id=admin_user_id,
                    limit=100,
                )
                candidates: list[dict] = []
                for ws in workspaces_list:
                    ws_id = str(ws.get("workspace_id") or ws.get("_id") or "")
                    if not ws_id:
                        continue
                    ws_title = str(ws.get("title") or ws_id)
                    for row in ws.get("analyses") or []:
                        if isinstance(row, dict) and row.get("kind") == "legal_effect_review":
                            candidates.append(
                                {
                                    **row,
                                    "workspace_id": ws_id,
                                    "workspace_title": ws_title,
                                }
                            )
                candidate_ids = [
                    str(item.get("analysis_id") or "")
                    for item in candidates
                    if item.get("analysis_id")
                ]
                if candidate_ids and hasattr(database_mod.db, "legal_effect_registry"):
                    reg_docs = await database_mod.db.legal_effect_registry.find(
                        {"_id": {"$in": candidate_ids}},
                        {"_id": 1},
                    ).to_list(length=len(candidate_ids))
                    existing_registry_ids.update(
                        str(doc.get("_id") or "") for doc in reg_docs
                    )
                pending = [
                    item
                    for item in candidates
                    if str(item.get("analysis_id") or "") not in existing_registry_ids
                ]
            except (PyMongoError, RegistryUnavailable):
                raise HTTPException(503, "legal_registry_unavailable") from None
    display_rows = [dict(r) if isinstance(r, dict) else r for r in rows[:25]]
    try:
        import app.database as database_mod

        if database_mod.db is not None and hasattr(database_mod.db, "users"):
            actor_ids: set[str] = set()
            for r in display_rows:
                if not isinstance(r, dict):
                    continue
                for k in ("reviewer_id", "published_by"):
                    val = str(r.get(k) or "").strip()
                    if val and val != "management-cli":
                        actor_ids.add(val)
                w = r.get("withdrawal")
                if isinstance(w, dict) and str(w.get("actor") or "").strip():
                    actor_ids.add(str(w.get("actor")).strip())
            if actor_ids:
                udocs = await database_mod.db.users.find(
                    {"_id": {"$in": sorted(actor_ids)}}, {"_id": 1, "email": 1}
                ).to_list(length=len(actor_ids))
                emails = {str(u["_id"]): str(u["email"]) for u in (udocs or []) if u.get("_id") and u.get("email")}
                for r in display_rows:
                    if not isinstance(r, dict):
                        continue
                    if str(r.get("reviewer_id") or "") in emails:
                        r["reviewer_label"] = emails[str(r["reviewer_id"])]
                    if str(r.get("published_by") or "") in emails:
                        r["published_by_label"] = emails[str(r["published_by"])]
                    w = r.get("withdrawal")
                    if isinstance(w, dict) and str(w.get("actor") or "") in emails:
                        r["withdrawal_actor_label"] = emails[str(w["actor"])]
    except Exception as error:
        logger.warning(
            "legal_registry_actor_email_lookup_failed",
            extra={"error_type": type(error).__name__},
        )
    return _admin_response(
        request,
        "admin_legal_registry.html",
        "registry",
        "Sổ theo dõi hiệu lực",
        {
            "rows": display_rows,
            "has_next": len(rows) > 25,
            "skip": skip,
            "pending": pending,
            "workspace_id": workspace_id,
        },
    )


@router.post("/workspaces/{workspace_id}/analyses/{analysis_id}/publish-legal-effect")
@limiter.limit(settings.SESSION_RATE_LIMIT)
async def publish_legal_effect(
    request: Request,
    workspace_id: str,
    analysis_id: str,
    confirmed: str = Form(...),
    _csrf=Depends(verify_csrf),
    current_user=Depends(optional_user),
    admin=Depends(require_admin),
):
    if confirmed != "yes":
        raise HTTPException(422, "publication_confirmation_required")
    _validate_id(analysis_id, "analysis")
    workspace, _, _ = await _owned_workspace(request, workspace_id, current_user)
    analysis = next(
        (
            row
            for row in workspace.get("analyses", [])
            if row.get("analysis_id") == analysis_id
        ),
        None,
    )
    if analysis is None:
        raise HTTPException(404, "review_not_found")
    try:
        record = publication_record(analysis, str(admin.get("_id") or ""))
        await publish_review(record)
    except ValueError as error:
        raise HTTPException(422, str(error)) from None
    except RegistryUnavailable:
        raise HTTPException(503, "legal_registry_write_unavailable") from None
    return RedirectResponse("/admin/legal-registry", status_code=303)


@router.post("/admin/legal-registry/{review_id}/withdraw")
@limiter.limit(settings.SESSION_RATE_LIMIT)
async def withdraw_legal_effect(
    request: Request,
    review_id: str,
    reason: str = Form(..., min_length=5, max_length=1000),
    _csrf=Depends(verify_csrf),
    admin=Depends(require_admin),
):
    _validate_id(review_id, "analysis")
    try:
        changed = await withdraw_review(review_id, str(admin.get("_id") or ""), reason)
    except ValueError:
        raise HTTPException(422, "withdrawal_reason_required") from None
    except RegistryUnavailable:
        raise HTTPException(503, "legal_registry_write_unavailable") from None
    if not changed:
        raise HTTPException(409, "review_not_published_reload")
    return RedirectResponse("/admin/legal-registry", status_code=303)
