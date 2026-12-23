import asyncio
import importlib.util
import logging
import re
from pathlib import Path
from typing import Any
import uuid

from fastapi import APIRouter, Depends, Form, HTTPException, Query, Request
from fastapi.encoders import jsonable_encoder
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.templating import Jinja2Templates

from app.api.dependencies import get_or_create_csrf_token, require_admin, verify_csrf
from app.config import get_settings, is_stateless_development
from app.database import (
    get_db,
    get_interaction,
    log_interaction,
    restore_evidence_contexts,
    update_evaluation,
)
from app.evaluation.online_metrics import sanitize_error_message
from app.paths import APP_ROOT
from app.rate_limit import limiter
from app.services.evaluation_lab import load_evaluation_lab
from app.services.provider_runtime import current_provider_calls

router = APIRouter()
logger = logging.getLogger(__name__)
settings = get_settings()
templates = Jinja2Templates(directory=APP_ROOT / "templates")
_BUNDLED_ANSWER_RUN_NAME = "answer-v3-golden50-expanded14962-rrf-dbsf-20260903"
_RAGAS_SERVERLESS_UNAVAILABLE_MSG = (
    "Chấm điểm AI tự động (Ragas) không khả dụng trên môi trường serverless rút gọn; "
    "chỉ hỗ trợ khi cài đặt đầy đủ ragas/openai."
)


def _ragas_runtime_available() -> bool:
    return (
        importlib.util.find_spec("ragas") is not None
        and importlib.util.find_spec("openai") is not None
    )
CURRENT_ANSWER_RUN = APP_ROOT.parent / Path(
    f"docs/evaluation/runs/{_BUNDLED_ANSWER_RUN_NAME}"
)
DEFAULT_ANSWER_RUN = APP_ROOT.parent / Path(
    "docs/evaluation/runs/answer-golden50-v4-remediated-20261118"
)
RUNS_ROOT = APP_ROOT.parent / "docs/evaluation/runs"


async def _run_advanced_rag(query: str):
    from app.services.rag_pipeline import run_advanced_rag

    return await run_advanced_rag(query)


async def _score_ragas_live(
    user_query: str,
    context: list[str],
    bot_response: str,
    *,
    reference_answer: str | None = None,
    force: bool = False,
):
    from app.services.evaluator import score_ragas_live

    return await score_ragas_live(
        user_query,
        context,
        bot_response,
        reference_answer=reference_answer,
        force=force,
    )


def _default_run_path() -> Path:
    if (
        CURRENT_ANSWER_RUN.name == _BUNDLED_ANSWER_RUN_NAME
        and (DEFAULT_ANSWER_RUN / "manifest.json").is_file()
    ):
        return DEFAULT_ANSWER_RUN
    return CURRENT_ANSWER_RUN


async def _load_recent_live_logs(limit: int = 15) -> list[dict[str, Any]]:
    if is_stateless_development(settings):
        return []
    try:
        collection = get_db().evaluation_logs
        cursor = (
            collection.find(
                {"contexts.0": {"$exists": True}},
                {
                    "_id": 1,
                    "trace_id": 1,
                    "timestamp": 1,
                    "user_query": 1,
                    "bot_response": 1,
                    "contexts": 1,
                    "metrics": 1,
                },
            )
            .sort("timestamp", -1)
            .limit(limit)
        )
        docs = await cursor.to_list(length=limit)
    except Exception as error:
        logger.warning(
            "evaluation_lab_live_logs_load_failed",
            extra={"error_type": type(error).__name__},
        )
        return []

    logs: list[dict[str, Any]] = []
    for item in docs or []:
        if not isinstance(item, dict):
            continue
        clean_ctx_count = sum(1 for c in (item.get("contexts") or []) if str(c).strip())
        if clean_ctx_count == 0:
            continue
        metrics = item.get("metrics") if isinstance(item.get("metrics"), dict) else {}
        faith = metrics.get("ragas_proxy_faithfulness")
        rel = metrics.get("ragas_proxy_answer_relevance")
        ts = item.get("timestamp")
        ts_text = ts.strftime("%d/%m/%Y %H:%M UTC") if hasattr(ts, "strftime") else str(ts or "")
        logs.append(
            {
                "trace_id": str(item.get("trace_id") or item.get("_id") or ""),
                "timestamp_text": ts_text,
                "user_query": str(item.get("user_query") or ""),
                "answer_preview": str(item.get("bot_response") or "")[:180],
                "context_count": clean_ctx_count,
                "observed_provider": str(metrics.get("observed_provider") or "unobserved"),
                "observed_model": str(metrics.get("observed_model") or "unobserved"),
                "faithfulness": round(float(faith), 4) if isinstance(faith, (int, float)) else None,
                "answer_relevance": round(float(rel), 4) if isinstance(rel, (int, float)) else None,
                "ragas_status": str(metrics.get("ragas_status") or "pending"),
            }
        )
    return logs


def _available_runs() -> list[str]:
    root = RUNS_ROOT.resolve()
    if not root.is_dir():
        return []
    return sorted(
        [
            path.name
            for path in root.iterdir()
            if re.fullmatch(r"[A-Za-z0-9_-]{1,160}", path.name)
            and path.is_dir()
            and path.resolve().parent == root
            and (path / "manifest.json").is_file()
            and any(
                (path / f"{kind}_results.json").is_file()
                for kind in ("answer", "retrieval")
            )
        ],
        reverse=True,
    )


@router.get("/admin/evaluations", response_class=HTMLResponse)
async def admin_evaluations(
    request: Request,
    run: str = Query(default="", max_length=160),
    case: str = Query(default="", max_length=100),
    _admin: dict = Depends(require_admin),
):
    csrf_token = get_or_create_csrf_token(request)
    live_logs = await _load_recent_live_logs(limit=20)
    try:
        runs = await asyncio.to_thread(_available_runs)
    except (OSError, RuntimeError):
        response = templates.TemplateResponse(
            request,
            "evaluation_lab.html",
            {
                "lab": {
                    "status": "unavailable",
                    "error_kind": "run_catalog_unavailable",
                },
                "admin_view": True,
                "admin_section": "evaluations",
                "page_title": "Chất lượng và kiểm chứng",
                "runs": [],
                "selected_run": "",
                "selected_case_id": "",
                "csrf_token": csrf_token,
                "live_logs": live_logs,
                "ragas_runtime_available": _ragas_runtime_available(),
            },
            status_code=503,
            headers={"Cache-Control": "no-store"},
        )
        if not request.cookies.get("csrf_token"):
            response.set_cookie(
                "csrf_token",
                csrf_token,
                httponly=True,
                secure=settings.APP_ENV == "production" or request.url.scheme == "https",
                samesite="strict",
            )
        return response

    default_run = _default_run_path()
    selected = run or (
        default_run.name
        if default_run.name in runs
        else (CURRENT_ANSWER_RUN.name if CURRENT_ANSWER_RUN.name in runs else next(iter(runs), ""))
    )
    if selected and selected not in runs:
        raise HTTPException(status_code=404, detail="Evaluation run not found")
    lab = await asyncio.to_thread(
        load_evaluation_lab, RUNS_ROOT / selected, case_id=case or None
    )
    response = templates.TemplateResponse(
        request,
        "evaluation_lab.html",
        {
            "lab": lab,
            "selected_case_id": case,
            "admin_view": True,
            "admin_section": "evaluations",
            "page_title": "Chất lượng và kiểm chứng",
            "runs": runs,
            "selected_run": selected,
            "archive_open": bool(run or case),
            "csrf_token": csrf_token,
            "live_logs": live_logs,
            "ragas_runtime_available": _ragas_runtime_available(),
        },
        headers={"Cache-Control": "no-store"},
    )
    if not request.cookies.get("csrf_token"):
        response.set_cookie(
            "csrf_token",
            csrf_token,
            httponly=True,
            secure=settings.APP_ENV == "production" or request.url.scheme == "https",
            samesite="strict",
        )
    return response


def _load_public_run_context(run: str, case: str) -> dict:
    try:
        runs = _available_runs()
    except (OSError, RuntimeError):
        runs = []
    if run:
        if run not in runs:
            raise HTTPException(status_code=404, detail="Evaluation run not found")
        target_path = RUNS_ROOT / run
        selected = run
    else:
        target_path = _default_run_path()
        selected = target_path.name
    lab = load_evaluation_lab(target_path, case_id=case or None)
    return {
        "lab": lab,
        "selected_case_id": case,
        "runs": runs,
        "selected_run": selected,
    }


@router.get("/evaluation-lab", response_class=HTMLResponse)
async def evaluation_lab(
    request: Request,
    run: str = Query(default="", max_length=160),
    case: str = Query(default="", max_length=100),
):
    context = await asyncio.to_thread(_load_public_run_context, run, case)
    context["admin_view"] = False
    return templates.TemplateResponse(
        request, "evaluation_lab.html", context
    )


@router.post("/admin/evaluations/score/{trace_id}")
@limiter.limit(settings.PUBLIC_EVALUATION_RATE_LIMIT)
async def admin_score_trace(
    request: Request,
    trace_id: str,
    _admin: dict = Depends(require_admin),
    _csrf: str = Depends(verify_csrf),
):
    interaction = await get_interaction(trace_id)
    if not interaction:
        raise HTTPException(status_code=404, detail="Không tìm thấy lượt hỏi đáp để chấm điểm.")

    raw_contexts = interaction.get("contexts") or []
    contexts = (
        restore_evidence_contexts(raw_contexts, interaction.get("context_provenance"))
        if isinstance(raw_contexts, list) and interaction.get("context_provenance")
        else [str(item) for item in raw_contexts]
    )
    clean_contexts = [c for c in contexts if str(c).strip()]
    if not clean_contexts:
        raise HTTPException(
            status_code=422,
            detail="Lượt này không có đoạn văn bản luật trích xuất (ví dụ: câu hỏi ngoài phạm vi hoặc tác vụ tổng hợp hồ sơ) nên không thể chấm điểm bám sát nguồn luật.",
        )
    try:
        outcome = await _score_ragas_live(
            str(interaction.get("user_query") or ""),
            clean_contexts,
            str(interaction.get("bot_response") or ""),
            force=True,
        )
    except ValueError as err:
        raise HTTPException(status_code=422, detail=sanitize_error_message(err)) from None
    except ModuleNotFoundError:
        raise HTTPException(status_code=503, detail=_RAGAS_SERVERLESS_UNAVAILABLE_MSG) from None
    except Exception as err:
        raise HTTPException(status_code=503, detail=sanitize_error_message(err)) from None

    scores = outcome.get("scores") or {}
    await update_evaluation(
        trace_id,
        faithfulness=scores.get("faithfulness"),
        answer_relevance=scores.get("answer_relevance"),
        status="ok",
        error=None,
        executed=True,
        provider_calls=current_provider_calls() or None,
    )
    return JSONResponse(
        {
            "trace_id": trace_id,
            "ragas_scores": scores,
            "judge_provider": outcome.get("judge_provider"),
            "judge_model": outcome.get("judge_model"),
            "status": "ok",
        },
        headers={"Cache-Control": "no-store"},
    )


@router.post("/admin/evaluations/live-run")
@limiter.limit(settings.CHAT_RATE_LIMIT)
async def admin_live_run(
    request: Request,
    _admin: dict = Depends(require_admin),
    _csrf: str = Depends(verify_csrf),
    query: str = Form(..., min_length=3, max_length=2000),
    reference_answer: str = Form(default="", max_length=4000),
):
    clean_query = query.strip()
    if len(clean_query) < 3:
        raise HTTPException(status_code=422, detail="Câu hỏi kiểm thử phải có ít nhất 3 ký tự.")
    clean_ref = reference_answer.strip() or None

    answer, contexts, latency = await _run_advanced_rag(clean_query)
    safe_contexts = [str(item) for item in (contexts or [])]
    safe_latency = jsonable_encoder(latency) if isinstance(latency, dict) else {}
    safe_provider_usage = jsonable_encoder((latency or {}).get("provider_usage") or {})
    trace_id = str(uuid.uuid4())
    try:
        await log_interaction(
            trace_id=trace_id,
            user_query=clean_query,
            bot_response=answer,
            contexts=safe_contexts,
            cached=False,
            session_id="admin-live-eval",
            user_id=str(_admin.get("_id") or ""),
            request_status="ok" if safe_contexts else "no_evidence",
            latency=safe_latency,
            observed_provider=str((latency or {}).get("observed_provider") or "unobserved"),
            observed_model=str((latency or {}).get("observed_model") or "unobserved"),
            provider_usage=safe_provider_usage,
            ragas_mode="live",
            ragas_status="pending",
            ragas_selected=True,
            ragas_executed=False,
            citation_count=0,
            context_count=len(safe_contexts),
            no_evidence=not bool(safe_contexts),
        )
    except Exception as error:
        logger.warning(
            "admin_live_run_log_interaction_failed",
            extra={"trace_id": trace_id, "error_type": type(error).__name__},
        )

    ragas_scores: dict[str, float] = {}
    judge_provider = None
    judge_model = None
    ragas_error = None
    if contexts:
        try:
            outcome = await _score_ragas_live(
                clean_query,
                contexts,
                answer,
                reference_answer=clean_ref,
                force=True,
            )
            ragas_scores = outcome.get("scores") or {}
            judge_provider = outcome.get("judge_provider")
            judge_model = outcome.get("judge_model")
            try:
                await update_evaluation(
                    trace_id,
                    faithfulness=ragas_scores.get("faithfulness"),
                    answer_relevance=ragas_scores.get("answer_relevance"),
                    status="ok",
                    error=None,
                    executed=True,
                )
            except Exception as error:
                logger.warning(
                    "admin_live_run_update_evaluation_failed",
                    extra={"trace_id": trace_id, "error_type": type(error).__name__},
                )
        except ModuleNotFoundError:
            ragas_error = _RAGAS_SERVERLESS_UNAVAILABLE_MSG
            try:
                await update_evaluation(
                    trace_id,
                    faithfulness=None,
                    answer_relevance=None,
                    status="disabled",
                    error={"error_type": "ModuleNotFoundError", "message": ragas_error},
                    executed=False,
                )
            except Exception as error:
                logger.warning(
                    "admin_live_run_update_evaluation_error_failed",
                    extra={"trace_id": trace_id, "error_type": type(error).__name__},
                )
        except Exception as err:
            ragas_error = sanitize_error_message(err)
            try:
                await update_evaluation(
                    trace_id,
                    faithfulness=None,
                    answer_relevance=None,
                    status="error",
                    error={"error_type": err.__class__.__name__, "message": ragas_error},
                    executed=True,
                )
            except Exception as error:
                logger.warning(
                    "admin_live_run_update_evaluation_error_failed",
                    extra={"trace_id": trace_id, "error_type": type(error).__name__},
                )
    else:
        ragas_error = "Không tìm thấy đoạn nguồn pháp lý nào để đánh giá."

    return JSONResponse(
        jsonable_encoder(
            {
                "trace_id": trace_id,
                "query": clean_query,
                "answer": answer,
                "contexts": [str(item)[:600] for item in (contexts or [])],
                "context_count": len(contexts or []),
                "ragas_scores": ragas_scores,
                "judge_provider": judge_provider,
                "judge_model": judge_model,
                "ragas_error": ragas_error,
                "latency": latency,
            }
        ),
        headers={"Cache-Control": "no-store"},
    )
