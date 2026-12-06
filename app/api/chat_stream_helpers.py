"""Shared chat guardrail, citation-check, and NDJSON error-persistence helpers."""

from __future__ import annotations

import json
import time
from typing import Any, Awaitable, Callable

import logfire

from app.evaluation.online_metrics import build_online_metrics, sanitize_error_message
from app.services.direct_llm import can_select_custom_llm_route, list_available_llm_targets
from app.services.runtime_errors import GuardrailUnavailableError, guardrail_error_reason


def guardrail_state(mode: str) -> dict:
    return {
        "mode": mode,
        "requested": mode != "off",
        "executed": False,
        "status": "not_run",
        "input_safe": None,
        "output_safe": None,
        "stages": {
            stage: {"status": "not_run", "safe": None, "error": None}
            for stage in ("input", "output")
        },
    }


def rollup_guardrail_status(state: dict) -> str:
    statuses = [item["status"] for item in state["stages"].values()]
    if "error" in statuses:
        return "error"
    if "rejected" in statuses:
        return "rejected"
    if all(item in {"passed", "skipped_deterministic"} for item in statuses):
        return "passed"
    return "not_run"


async def run_guardrail(stage: str, mode: str, state: dict, check, *args):
    if mode == "off":
        return True, "", 0.0
    started = time.perf_counter()
    state["executed"] = True
    result = state["stages"][stage]
    try:
        safe, fallback = await check(*args)
        if type(safe) is not bool:
            raise GuardrailUnavailableError(stage, "invalid_decision")
        result.update(status="passed" if safe else "rejected", safe=safe)
    except Exception as error:
        if not isinstance(error, GuardrailUnavailableError):
            error = GuardrailUnavailableError(stage, type(error).__name__)
        reason = guardrail_error_reason(getattr(error, "reason", None))
        result.update(
            status="error",
            safe=None,
            error={"type": "GuardrailUnavailableError", "stage": stage, "reason": reason},
        )
        if mode == "enforce":
            raise error
        safe, fallback = True, ""
    finally:
        state[f"{stage}_safe"] = result["safe"]
        state["status"] = rollup_guardrail_status(state)
    if mode == "shadow" and result["status"] != "passed":
        logfire.warning(
            "Shadow guardrail observation",
            stage=stage,
            status=result["status"],
            error_kind=(result["error"] or {}).get("reason"),
        )
    return safe if mode == "enforce" else True, fallback, round(time.perf_counter() - started, 4)


def skip_deterministic_output_guardrail(state: dict) -> tuple[bool, str, float]:
    state["output_safe"] = True
    state["stages"]["output"] = {
        "status": "skipped_deterministic",
        "safe": True,
        "error": None,
    }
    state["status"] = rollup_guardrail_status(state)
    return True, "", 0.0


def ndjson_line(payload: dict[str, Any]) -> str:
    return json.dumps(payload, ensure_ascii=False) + "\n"


def build_index_llm_controls(
    current_user: dict | None = None,
    active_settings: Any = None,
    *,
    default_settings: Any = None,
) -> dict[str, Any]:
    s = active_settings if active_settings is not None else default_settings
    allowed = can_select_custom_llm_route(current_user, settings=s)
    return {
        "can_select_llm_route": allowed,
        "llm_targets": list_available_llm_targets(s) if allowed else [],
    }


def resolve_web_mode(
    web_mode: str | None,
    current_user: dict | None = None,
    active_settings: Any = None,
    *,
    default_settings: Any = None,
) -> str:
    s = active_settings if active_settings is not None else default_settings
    if not can_select_custom_llm_route(current_user, settings=s):
        return "auto"
    normalized = (web_mode or "auto").strip().lower()
    return normalized if normalized in {"auto", "force", "off"} else "auto"


def verify_clause_citations(
    answer: str,
    contexts: list[str],
) -> tuple[str, dict[str, Any]]:
    from app.services.citation_clause_guard import (
        correct_clause_citations,
        drop_ungrounded_document_citations,
    )

    adjustments: dict[str, Any] = {}
    corrected, clause_changes = correct_clause_citations(answer, contexts)
    if clause_changes:
        adjustments["citation_clause_changes"] = clause_changes
    corrected, ungrounded = drop_ungrounded_document_citations(corrected, contexts)
    if ungrounded:
        adjustments["ungrounded_citations_removed"] = ungrounded
    return corrected, adjustments


async def persist_stream_technical_error(
    *,
    persist_interaction: Callable[..., Awaitable[Any]],
    trace_id: str,
    user_query: str,
    session_id: str | None,
    stage: str,
    error_type: str,
    error_message: Any,
    bot_response: str,
    contexts: list[str],
    latency: dict[str, float],
    input_safe: bool | None = True,
    observed_provider: str | None = None,
    observed_model: str | None = None,
    provider_usage: dict[str, Any] | None = None,
) -> str:
    tech_error = {
        "stage": stage,
        "error_type": error_type,
        "message": sanitize_error_message(error_message),
    }
    metrics = build_online_metrics(
        trace_id=trace_id,
        request_status="technical_error",
        latency=latency,
        context_used=contexts,
        bot_response=bot_response,
        cached=False,
        input_safe=input_safe,
        technical_error=tech_error,
        observed_provider=observed_provider,
        observed_model=observed_model,
        provider_usage=provider_usage,
        ragas_mode="off",
        ragas_sample_rate=0.0,
    )
    await persist_interaction(
        trace_id=trace_id,
        user_query=user_query,
        bot_response=bot_response,
        contexts=contexts,
        cached=False,
        session_id=session_id,
        request_status="technical_error",
        technical_error=tech_error,
        latency=metrics.latency,
        observed_provider=metrics.observed_provider,
        observed_model=metrics.observed_model,
        provider_usage=metrics.provider_usage,
        ragas_mode=metrics.ragas_mode,
        ragas_status=metrics.ragas_status,
        ragas_selected=False,
        ragas_executed=False,
        citation_count=0,
        context_count=len(contexts),
        no_evidence=False,
    )
    return ndjson_line({"type": "error", "status": 503, "message": bot_response})
