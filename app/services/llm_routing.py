"""Stateless LLM routing policies, text/token sanitizers, and OpenAI-compatible payload builders."""

from __future__ import annotations

from contextlib import contextmanager
from contextvars import ContextVar
from dataclasses import dataclass
from enum import Enum
import re
from typing import Any

from app.account_database import effective_role
from app.evaluation.provider_catalog import (
    RUNTIME_PROVIDER_LABELS,
    RUNTIME_PROVIDER_MODELS,
)

_JSON_FENCE_RE = re.compile(
    r"^\s*```(?:json|JSON)?\s*\r?\n?(.*?)\r?\n?\s*```\s*$",
    re.DOTALL,
)
_CLOSED_THINK_BLOCK_RE = re.compile(r"<think>.*?</think>", re.DOTALL | re.IGNORECASE)
_GOOGLE_MODEL_ID_RE = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,127}")
_OPENAI_MODEL_ID_RE = re.compile(r"[A-Za-z0-9][A-Za-z0-9._:/-]{0,127}")
_REASONING_MODEL_MARKERS = (
    "qwen",
    "gpt-oss",
    "deepseek",
    "reasoner",
    "thinking",
    "o1",
    "o3",
)


def _strip_reasoning_blocks(text: str) -> str:
    if not isinstance(text, str) or "<think>" not in text.lower():
        return text
    return _CLOSED_THINK_BLOCK_RE.sub("", text).strip()


def _safe_token_int(value: Any) -> int | None:
    return value if type(value) is int and 0 <= value <= 10**12 else None


def strip_markdown_json_fence(text: str) -> str:
    """Strip outer Markdown ```json ... ``` fences before JSON validation."""
    if not isinstance(text, str):
        return ""
    stripped = _strip_reasoning_blocks(text).strip()
    match = _JSON_FENCE_RE.match(stripped)
    if match:
        return match.group(1).strip()
    if "```" in stripped:
        block = re.search(
            r"```(?:json|JSON)?\s*\r?\n?(.*?)\r?\n?\s*```",
            stripped,
            re.DOTALL,
        )
        if block:
            candidate = block.group(1).strip()
            if candidate.startswith(("{", "[")):
                return candidate
    return stripped


_strip_json_fences = strip_markdown_json_fence


class _ProviderText(str):
    """Keep the public text API while retaining usage and model identity."""

    def __new__(
        cls,
        text: str,
        usage: dict,
        finish_reason: str | None = "STOP",
        *,
        observed_model: str | None = None,
    ):
        result = super().__new__(cls, text)
        result.usage = {
            key: value
            for key, value in usage.items()
            if type(value) is int and 0 <= value <= 10**12
        }
        if isinstance(finish_reason, str) and finish_reason:
            result.usage["finish_reason"] = finish_reason
        result.observed_model = observed_model
        return result


def _cooldown_key(provider: str, model: str) -> str:
    return f"{provider}:{model}"


class LLMUseCase(str, Enum):
    ANSWER = "answer"
    GUARDRAIL = "guardrail"
    EVALUATION = "evaluation"
    STRUCTURED_ANALYSIS = "structured_analysis"


@dataclass(frozen=True)
class LLMRoutingPolicy:
    use_case: LLMUseCase
    providers: tuple[str, ...]


@dataclass(frozen=True)
class LLMRouteSelection:
    provider: str = "auto"
    model: str | None = None

    def normalized_provider(self) -> str:
        raw = (self.provider or "auto").strip().lower()
        return raw or "auto"

    def cache_key(self) -> str:
        prov = self.normalized_provider()
        if prov == "auto":
            return "auto:"
        return f"{prov}:{(self.model or '').strip()}"


_active_llm_route: ContextVar[LLMRouteSelection | None] = ContextVar(
    "active_llm_route",
    default=None,
)


@contextmanager
def llm_route_scope(route: LLMRouteSelection | None):
    token = _active_llm_route.set(route)
    try:
        yield
    finally:
        _active_llm_route.reset(token)


def can_select_custom_llm_route(
    user: dict | None = None,
    *,
    settings: Any = None,
    default_settings: Any = None,
) -> bool:
    active_settings = settings or default_settings
    app_env = getattr(active_settings, "APP_ENV", "production")
    if app_env in {"development", "test"}:
        return True
    return bool(
        user
        and user.get("status", "active") == "active"
        and user.get("email_verified")
        and effective_role(user) == "admin"
    )


def _sanitize_model_id(provider: str, model: str | None) -> str | None:
    raw = (model or "").strip()
    if not raw or ".." in raw:
        return None
    if provider in {"gemini", "google_vertex_ai"}:
        raw = raw.removeprefix("models/")
        return raw if _GOOGLE_MODEL_ID_RE.fullmatch(raw) else None
    return raw if _OPENAI_MODEL_ID_RE.fullmatch(raw) else None


def resolve_llm_route(
    provider: str | None = None,
    model: str | None = None,
    *,
    user: dict | None = None,
    settings: Any = None,
    default_settings: Any = None,
) -> LLMRouteSelection:
    active_settings = settings or default_settings
    if not can_select_custom_llm_route(
        user,
        settings=active_settings,
        default_settings=default_settings,
    ):
        return LLMRouteSelection("auto", None)
    chosen_provider = (provider or "auto").strip().lower() or "auto"
    if chosen_provider == "auto":
        return LLMRouteSelection("auto", None)
    valid_providers = {
        "google_vertex_ai",
        "gemini",
        "groq",
        "openrouter",
        "nvidia",
        "omnigate",
    }
    if chosen_provider not in valid_providers:
        return LLMRouteSelection("auto", None)
    clean_model = _sanitize_model_id(chosen_provider, model)
    return LLMRouteSelection(chosen_provider, clean_model)


def list_available_llm_targets(
    active_settings: Any = None,
    *,
    default_settings: Any = None,
) -> list[dict[str, str]]:
    s = active_settings or default_settings
    targets: list[dict[str, str]] = []
    if not bool(getattr(s, "USE_LEGACY_FREE_PIPELINE", False)):
        vertex_model = str(getattr(s, "VERTEX_LLM_MODEL", "gemini-3.5-flash"))
        targets.append(
            {
                "provider": "google_vertex_ai",
                "model": vertex_model,
                "label": f"{RUNTIME_PROVIDER_LABELS['google_vertex_ai']} · {vertex_model}",
            }
        )
    key_map = (
        ("gemini", getattr(s, "GEMINI_API_KEY", None)),
        ("groq", getattr(s, "GROQ_API_KEY", None)),
        ("openrouter", getattr(s, "OPENROUTER_API_KEY", None)),
        ("nvidia", getattr(s, "NVIDIA_API_KEY", None)),
        ("omnigate", getattr(s, "LITELLM_MASTER_KEY", None)),
    )
    for provider_id, api_key in key_map:
        if not api_key:
            continue
        label_prefix = RUNTIME_PROVIDER_LABELS[provider_id]
        for model_id in RUNTIME_PROVIDER_MODELS[provider_id]:
            targets.append(
                {
                    "provider": provider_id,
                    "model": model_id,
                    "label": f"{label_prefix} · {model_id}",
                }
            )
    return targets


def routing_policy_for(use_case: LLMUseCase) -> LLMRoutingPolicy:
    if use_case is LLMUseCase.EVALUATION:
        providers = (
            "google_vertex_ai",
            "gemini",
            "nvidia",
            "groq",
            "openrouter",
            "omnigate",
        )
    else:
        providers = ("google_vertex_ai", "openrouter", "gemini", "nvidia", "groq")
    return LLMRoutingPolicy(use_case=use_case, providers=providers)


@dataclass(frozen=True)
class LLMGenerationResult:
    text: str
    observed_provider: str
    observed_model: str
    observed: bool = False
    status: str = "success"
    project: str | None = None
    location: str | None = None
    provider_latency_ms: float | None = None
    fallback_used: bool = False
    primary_error_kind: str | None = None
    finish_reason: str | None = None
    prompt_token_count: int | None = None
    output_token_count: int | None = None
    thought_token_count: int | None = None
    total_token_count: int | None = None
    max_output_tokens: int | None = None
    thinking_level: str = "DEFAULT"


def _effective_direct_max_tokens(
    model: str,
    max_output_tokens: int,
    use_case: LLMUseCase,
) -> int:
    if use_case == LLMUseCase.GUARDRAIL:
        lowered = model.lower()
        if any(marker in lowered for marker in _REASONING_MODEL_MARKERS):
            return max(max_output_tokens, 512)
        return max(max_output_tokens, 256)
    return max_output_tokens


def build_openai_compatible_payload(
    *,
    model: str,
    prompt: str,
    system_prompt: str,
    max_output_tokens: int,
    stream: bool = False,
    response_mime_type: str | None = None,
    thinking_level: Any = None,
) -> tuple[dict[str, Any], dict[str, Any]]:
    messages = []
    if system_prompt:
        messages.append({"role": "system", "content": system_prompt})
    messages.append({"role": "user", "content": prompt})
    base_payload: dict[str, Any] = {
        "model": model,
        "messages": messages,
        "temperature": 0.2,
        "max_tokens": max_output_tokens,
    }
    if stream:
        base_payload["stream"] = True
    payload = dict(base_payload)
    if response_mime_type == "application/json":
        payload["response_format"] = {"type": "json_object"}
    if thinking_level is not None:
        level_str = str(getattr(thinking_level, "value", thinking_level)).upper()
        lowered_model = model.lower()
        if level_str == "MINIMAL" and any(
            marker in lowered_model for marker in _REASONING_MODEL_MARKERS
        ):
            payload["reasoning_effort"] = "low"
    return base_payload, payload
