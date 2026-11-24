from __future__ import annotations

from collections import deque
from contextvars import ContextVar
from functools import wraps
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from threading import Lock
import time
from typing import Any


@dataclass(frozen=True)
class ProviderEvent:
    provider: str
    model: str
    use_case: str
    success: bool
    error_kind: str | None
    latency_ms: float | None
    fallback_used: bool
    timestamp: str
    prompt_token_count: int | None = None
    output_token_count: int | None = None
    thinking_token_count: int | None = None
    total_token_count: int | None = None
    call_kind: str = "llm"
    request_count: int | None = None


_events: deque[ProviderEvent] = deque(maxlen=200)
_lock = Lock()
_request_calls: ContextVar[list[dict[str, Any]] | None] = ContextVar(
    "provider_calls", default=None
)


def capture_provider_usage(operation):
    """Bind usage and supported HTTP accounting to one request."""

    @wraps(operation)
    async def wrapped(*args, **kwargs):
        from app.config import get_settings
        from app.services.provider_http_budget import provider_http_budget_scope

        limit = getattr(get_settings(), "PROVIDER_HTTP_ATTEMPT_LIMIT", None)
        with provider_http_budget_scope(limit=limit):
            token = _request_calls.set([])
            try:
                return await operation(*args, **kwargs)
            finally:
                _request_calls.reset(token)
    return wrapped


def current_provider_http_budget():
    """Return the active HTTP ledger without mixing it into LLM usage events."""

    from app.services.provider_http_budget import current_provider_http_budget as current

    return current()


def current_provider_calls() -> list[dict[str, Any]] | None:
    calls = _request_calls.get()
    return [dict(call) for call in calls] if calls is not None else None


def record_provider_event(event: ProviderEvent) -> None:
    with _lock:
        _events.append(event)
    calls = _request_calls.get()
    if calls is not None:
        # Bound a single request without silently dropping token-bearing events.
        if len(calls) < 200:
            calls.append(asdict(event))
        else:
            calls[-1]['dropped_calls'] = calls[-1].get('dropped_calls', 0) + 1


def record_generation_result(result: Any, use_case: str) -> None:
    record_provider_event(
        ProviderEvent(
            provider=str(result.observed_provider)[:100],
            model=str(result.observed_model)[:200],
            use_case=use_case[:50],
            success=result.status == "success",
            error_kind=(
                None if result.status == "success" else str(result.status)[:50]
            ),
            latency_ms=result.provider_latency_ms,
            fallback_used=bool(result.fallback_used),
            timestamp=datetime.now(timezone.utc).isoformat(),
            prompt_token_count=result.prompt_token_count,
            output_token_count=result.output_token_count,
            thinking_token_count=result.thought_token_count,
            total_token_count=result.total_token_count,
        )
    )


_PROVIDER_DB_ALIASES: dict[str, tuple[str, ...]] = {
    "google_vertex_ai": ("google_vertex_ai", "vertex", "vertex_ai"),
    "openrouter": ("openrouter",),
    "gemini": ("gemini",),
    "nvidia": ("nvidia", "nvidia_nim"),
    "groq": ("groq",),
    "omnigate": ("omnigate", "litellm"),
}


def _aggregate_db_provider_metrics(
    db_providers: list[dict[str, Any]] | None,
) -> dict[str, dict[str, Any]]:
    """Collapse per-(provider, model) DB stats rows into canonical provider buckets."""
    buckets: dict[str, dict[str, Any]] = {}
    if not db_providers:
        return buckets
    alias_lookup = {
        alias: canonical
        for canonical, aliases in _PROVIDER_DB_ALIASES.items()
        for alias in aliases
    }
    for row in db_providers:
        if not isinstance(row, dict):
            continue
        ident = row.get("_id") if isinstance(row.get("_id"), dict) else {}
        raw_provider = str(ident.get("provider") or "").strip().lower()
        canonical = alias_lookup.get(raw_provider)
        if not canonical:
            continue
        reqs = int(row.get("requests") or 0)
        if reqs <= 0:
            continue
        avg_s = row.get("avg_seconds")
        entry = buckets.setdefault(canonical, {"requests": 0, "_weighted_s": 0.0, "_weighted_reqs": 0, "models": []})
        entry["requests"] += reqs
        if isinstance(avg_s, (int, float)):
            entry["_weighted_s"] += float(avg_s) * reqs
            entry["_weighted_reqs"] += reqs
        model_name = str(ident.get("model") or "").strip()
        if model_name and model_name not in entry["models"]:
            entry["models"].append(model_name)
    for entry in buckets.values():
        w_reqs = entry.pop("_weighted_reqs")
        w_sum = entry.pop("_weighted_s")
        entry["avg_seconds"] = round(w_sum / w_reqs, 3) if w_reqs > 0 else None
    return buckets


def provider_status_snapshot(
    settings: Any,
    cooldowns: dict[str, float] | None = None,
    *,
    db_providers: list[dict[str, Any]] | None = None,
) -> list[dict[str, Any]]:
    from app.evaluation.provider_catalog import RUNTIME_PROVIDER_MODELS

    configured = {
        "google_vertex_ai": not bool(settings.USE_LEGACY_FREE_PIPELINE),
        "openrouter": bool(settings.OPENROUTER_API_KEY),
        "gemini": bool(settings.GEMINI_API_KEY),
        "nvidia": bool(settings.NVIDIA_API_KEY),
        "groq": bool(settings.GROQ_API_KEY),
        "omnigate": bool(
            getattr(settings, "OMNIGATE_API_KEY", None)
            or getattr(settings, "LITELLM_MASTER_KEY", None)
        ),
    }
    now = time.time()
    cooldown_map = cooldowns or {}
    db_metrics = _aggregate_db_provider_metrics(db_providers)
    with _lock:
        latest = {event.provider: event for event in _events}
    rows = []
    for provider, is_configured in configured.items():
        event = latest.get(provider)
        models = RUNTIME_PROVIDER_MODELS.get(provider, ())
        all_models_cooling = bool(models) and all(
            cooldown_map.get(f"{provider}:{model_id}", 0) > now
            for model_id in models
        )
        in_cooldown = bool(cooldown_map.get(provider, 0) > now or all_models_cooling)
        db_stat = db_metrics.get(provider) or {}
        db_requests = int(db_stat.get("requests") or 0)
        if not is_configured:
            state = "NOT CONFIGURED"
        elif in_cooldown:
            state = "COOLDOWN"
        elif event is not None:
            state = "HEALTHY" if event.success else "DEGRADED"
        elif db_providers is not None and db_requests > 0:
            state = "ACTIVE_IN_DB"
        else:
            state = "UNKNOWN"
        row_data: dict[str, Any] = {
            "provider": provider,
            "configured": is_configured,
            "state": state,
            "recent": asdict(event) if event else None,
        }
        if db_providers is not None:
            row_data["db_requests"] = db_requests
            row_data["db_avg_seconds"] = db_stat.get("avg_seconds")
            row_data["db_models"] = db_stat.get("models") or []
        rows.append(row_data)
    return rows
