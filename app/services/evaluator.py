from __future__ import annotations

import asyncio
import concurrent.futures
import math
import os
import sys
import types
from datetime import datetime, timezone
from typing import Any, Callable, List, Optional, Type

import logfire
import httpx

from app.config import get_settings, system_ssl_context
from app.evaluation.online_metrics import is_sampled_for_ragas, sanitize_error_message
from app.services.provider_runtime import capture_provider_usage, current_provider_calls, record_provider_event, ProviderEvent

settings = get_settings()
_GEMINI_OPENAI_BASE_URL = "https://generativelanguage.googleapis.com/v1beta/openai/"
_RAGAS_CANDIDATE_TIMEOUT_SECONDS = 120.0


def _make_usage_hook(provider_name: str) -> Callable[[httpx.Response], Any]:
    async def _hook(response: httpx.Response) -> None:
        """Read usage only; never retain or log request prompts or response bodies."""
        if not response.request.url.path.endswith("/chat/completions"):
            return  # Embedding accounting is explicitly outside the LLM ledger.
        await response.aread()
        try:
            body = response.json()
        except ValueError:
            body = {}
        body = body if isinstance(body, dict) else {}
        usage = body.get("usage") if isinstance(body.get("usage"), dict) else {}
        details = usage.get("completion_tokens_details") if isinstance(usage.get("completion_tokens_details"), dict) else {}

        def token(value: Any) -> Optional[int]:
            return value if type(value) is int and 0 <= value <= 10**12 else None

        record_provider_event(ProviderEvent(
            provider=provider_name,
            model=str(body.get("model") or "unobserved")[:200],
            use_case="evaluation",
            success=response.is_success,
            error_kind=None if response.is_success else "http_" + str(response.status_code),
            latency_ms=None,
            fallback_used=False,
            timestamp=datetime.now(timezone.utc).isoformat(),
            prompt_token_count=token(usage.get("prompt_tokens")),
            output_token_count=token(usage.get("completion_tokens")),
            thinking_token_count=token(details.get("reasoning_tokens")),
            total_token_count=token(usage.get("total_tokens")),
        ))

    return _hook


capture_judge_usage = _hook = _make_usage_hook("omnigate")


def _normalize_omnigate_base_url(raw_url: str | None) -> str:
    cleaned = (raw_url or "").strip().rstrip("/")
    if not cleaned:
        return ""
    if cleaned.endswith("/v1"):
        return cleaned
    return f"{cleaned}/v1"


def _run_sync(coro: Any) -> Any:
    try:
        asyncio.get_running_loop()
    except RuntimeError:
        return asyncio.run(coro)
    with concurrent.futures.ThreadPoolExecutor(max_workers=1) as pool:
        return pool.submit(asyncio.run, coro).result()


def _install_ragas_vertex_shim() -> None:
    """Satisfy a stale optional Ragas import without installing Vertex AI."""
    package_name = "langchain_community.chat_models"
    module_name = f"{package_name}.vertexai"
    if module_name in sys.modules:
        return
    package = sys.modules.get(package_name)
    if package is None:
        package = types.ModuleType(package_name)
        package.__path__ = []
        sys.modules[package_name] = package
    vertex_module = types.ModuleType(module_name)
    vertex_module.ChatVertexAI = None
    sys.modules[module_name] = vertex_module


def _numeric_score(result: object, metric_name: str) -> float:
    value = getattr(result, "value", result)
    score = float(value)
    if not math.isfinite(score):
        raise ValueError(f"{metric_name} returned a non-finite score")
    if -0.05 <= score < 0.0:
        score = 0.0
    elif 1.0 < score <= 1.0001:
        score = 1.0
    if not 0.0 <= score <= 1.0:
        raise ValueError(f"{metric_name} returned an invalid score")
    return round(score, 4)


def _make_vertex_ragas_llm(vertex_provider: Any, *, max_output_tokens: int = 1536) -> Any:
    from ragas.llms.base import InstructorBaseRagasLLM

    class _VertexRagasLLM(InstructorBaseRagasLLM):
        def __init__(self, provider: Any, tokens: int) -> None:
            self._vertex = provider
            self._max_output_tokens = tokens

        def generate(self, prompt: str, response_model: Type[Any]) -> Any:
            return _run_sync(self.agenerate(prompt, response_model))

        async def agenerate(self, prompt: str, response_model: Type[Any]) -> Any:
            return await self._vertex.generate_structured(
                prompt,
                response_model=response_model,
                max_output_tokens=self._max_output_tokens,
            )

    return _VertexRagasLLM(vertex_provider, max_output_tokens)


def _make_vertex_ragas_embeddings(vertex_provider: Any, *, dimensionality: int = 768) -> Any:
    from ragas.embeddings.base import BaseRagasEmbedding

    class _VertexRagasEmbeddings(BaseRagasEmbedding):
        def __init__(self, provider: Any, dims: int) -> None:
            super().__init__()
            self._vertex = provider
            self._dims = dims

        def embed_text(self, text: str, **kwargs: Any) -> List[float]:
            return _run_sync(self.aembed_text(text, **kwargs))

        async def aembed_text(self, text: str, **kwargs: Any) -> List[float]:
            res = await self._vertex.embed_query(
                text,
                output_dimensionality=self._dims,
                task="question_answering",
            )
            return [float(x) for x in res.values]

    return _VertexRagasEmbeddings(vertex_provider, dimensionality)


def _make_cascade_embeddings(backends: list[Any]) -> Any:
    from ragas.embeddings.base import BaseRagasEmbedding

    class _CascadeRagasEmbeddings(BaseRagasEmbedding):
        def __init__(self, items: list[Any]) -> None:
            super().__init__()
            self._items = [item for item in items if item is not None]

        def embed_text(self, text: str, **kwargs: Any) -> List[float]:
            last_error: Exception | None = None
            for item in self._items:
                try:
                    return item.embed_text(text, **kwargs)
                except Exception as err:
                    last_error = err
            raise last_error or RuntimeError("No Ragas embedding backend available")

        async def aembed_text(self, text: str, **kwargs: Any) -> List[float]:
            last_error: Exception | None = None
            for item in self._items:
                try:
                    return await item.aembed_text(text, **kwargs)
                except Exception as err:
                    last_error = err
            raise last_error or RuntimeError("No Ragas embedding backend available")

    return _CascadeRagasEmbeddings(backends)


async def _build_ragas_candidates(*, force: bool = False) -> list[dict[str, Any]]:
    """Build ordered Ragas judge candidates: Vertex AI -> Gemini Direct -> OmniGate."""
    _install_ragas_vertex_shim()
    from openai import AsyncOpenAI
    from ragas.embeddings import embedding_factory
    from ragas.llms import llm_factory

    candidates: list[dict[str, Any]] = []
    vertex_provider = None
    vertex_embeddings = None
    if (
        not getattr(settings, "USE_LEGACY_FREE_PIPELINE", False)
        and (
            getattr(settings, "GOOGLE_CLOUD_PROJECT", None)
            or os.getenv("GOOGLE_APPLICATION_CREDENTIALS")
            or os.getenv("GOOGLE_SERVICE_ACCOUNT_JSON")
        )
    ):
        try:
            from app.services.vertex_ai import get_vertex_provider

            vertex_provider = get_vertex_provider()
            vertex_embeddings = _make_vertex_ragas_embeddings(vertex_provider)
        except Exception:
            vertex_provider = None
            vertex_embeddings = None

    gemini_key = (getattr(settings, "GEMINI_API_KEY", None) or "").strip()
    gemini_embeddings = None
    gemini_emb_client = None
    if gemini_key:
        gemini_emb_client = AsyncOpenAI(
            api_key=gemini_key,
            base_url=_GEMINI_OPENAI_BASE_URL,
            timeout=20.0,
            max_retries=0,
            http_client=httpx.AsyncClient(verify=system_ssl_context()),
        )
        gemini_embeddings = embedding_factory(
            "openai",
            model="gemini-embedding-001",
            client=gemini_emb_client,
        )

    if vertex_provider is not None and vertex_embeddings is not None:
        vertex_model = (getattr(settings, "VERTEX_LLM_MODEL", None) or "gemini-3.5-flash").strip()
        candidates.append(
            {
                "provider": "vertex_ai",
                "model": vertex_model,
                "llm": _make_vertex_ragas_llm(vertex_provider, max_output_tokens=4096),
                "embeddings": vertex_embeddings,
                "close": None,
            }
        )

    if gemini_key:
        gemini_client = AsyncOpenAI(
            api_key=gemini_key,
            base_url=_GEMINI_OPENAI_BASE_URL,
            timeout=20.0,
            max_retries=0,
            http_client=httpx.AsyncClient(
                verify=system_ssl_context(),
                event_hooks={"response": [_make_usage_hook("gemini")]},
            ),
        )
        gemini_model = (getattr(settings, "RAGAS_GEMINI_MODEL", None) or "gemini-2.5-flash").strip()

        async def _close_gemini() -> None:
            try:
                await gemini_client.close()
            finally:
                if gemini_emb_client is not None:
                    await gemini_emb_client.close()

        candidates.append(
            {
                "provider": "gemini",
                "model": gemini_model,
                "llm": llm_factory(gemini_model, client=gemini_client, temperature=0, max_tokens=4096),
                "embeddings": _make_cascade_embeddings([vertex_embeddings, gemini_embeddings]),
                "close": _close_gemini,
            }
        )

    omnigate_url = _normalize_omnigate_base_url(getattr(settings, "OMNIGATE_BASE_URL", ""))
    omnigate_key = (
        getattr(settings, "OMNIGATE_API_KEY", None)
        or getattr(settings, "LITELLM_MASTER_KEY", None)
        or ""
    ).strip()
    if omnigate_url and omnigate_key:
        omni_client = AsyncOpenAI(
            api_key=omnigate_key,
            base_url=omnigate_url,
            timeout=20.0,
            max_retries=0,
            http_client=httpx.AsyncClient(
                verify=system_ssl_context(),
                event_hooks={"response": [_make_usage_hook("omnigate")]},
            ),
        )
        omni_model = (getattr(settings, "OMNIGATE_RAGAS_MODEL", None) or "legal-core-model").strip()
        omni_embed = embedding_factory("openai", model="legal-embedding-model", client=omni_client)
        candidates.append(
            {
                "provider": "omnigate",
                "model": omni_model,
                "llm": llm_factory(omni_model, client=omni_client, temperature=0, max_tokens=4096),
                "embeddings": _make_cascade_embeddings([omni_embed, vertex_embeddings, gemini_embeddings]),
                "close": omni_client.close,
            }
        )

    return candidates


def _instantiate_ragas_metrics(
    llm: Any,
    embeddings: Any,
    *,
    include_reference: bool,
) -> list[tuple[str, Any]]:
    _install_ragas_vertex_shim()
    from ragas.metrics.collections import (
        AnswerAccuracy,
        AnswerRelevancy,
        ContextPrecisionWithReference,
        ContextRecall,
        Faithfulness,
    )

    metrics: list[tuple[str, Any]] = [
        ("faithfulness", Faithfulness(llm=llm)),
        ("answer_relevance", AnswerRelevancy(llm=llm, embeddings=embeddings, strictness=1)),
    ]
    if include_reference:
        metrics.extend(
            [
                ("answer_accuracy", AnswerAccuracy(llm=llm)),
                ("context_precision", ContextPrecisionWithReference(llm=llm)),
                ("context_recall", ContextRecall(llm=llm)),
            ]
        )
    return metrics


async def _evaluate_metric(
    metric_key: str,
    metric: Any,
    *,
    user_query: str,
    bot_response: str,
    contexts: list[str],
    reference_answer: str | None,
) -> float:
    if metric_key == "faithfulness":
        result = await metric.ascore(
            user_input=user_query,
            response=bot_response,
            retrieved_contexts=contexts,
        )
    elif metric_key == "answer_relevance":
        result = await metric.ascore(
            user_input=user_query,
            response=bot_response,
        )
    elif metric_key == "answer_accuracy":
        result = await metric.ascore(
            user_input=user_query,
            response=bot_response,
            reference=reference_answer or "",
        )
    elif metric_key == "context_precision":
        result = await metric.ascore(
            user_input=user_query,
            reference=reference_answer or "",
            retrieved_contexts=contexts,
        )
    elif metric_key == "context_recall":
        result = await metric.ascore(
            user_input=user_query,
            retrieved_contexts=contexts,
            reference=reference_answer or "",
        )
    else:
        raise ValueError(f"Unsupported Ragas metric: {metric_key}")
    return _numeric_score(result, metric_key)


async def score_ragas_live(
    user_query: str,
    context: List[str],
    bot_response: str,
    *,
    reference_answer: Optional[str] = None,
    force: bool = False,
) -> dict[str, Any]:
    """Run live Ragas evaluation across Vertex AI -> Gemini Direct -> OmniGate."""
    clean_contexts = [str(item) for item in (context or []) if str(item).strip()]
    if not clean_contexts:
        raise ValueError("Không có context để đánh giá Ragas.")
    clean_reference = (reference_answer or "").strip() or None
    include_reference = clean_reference is not None
    candidates = await _build_ragas_candidates(force=force)
    if not candidates:
        raise RuntimeError("Chưa cấu hình judge Ragas (Vertex AI, Gemini hoặc OmniGate).")

    errors: list[dict[str, str]] = []
    try:
        for candidate in candidates:
            provider = str(candidate.get("provider") or "unknown")
            model = str(candidate.get("model") or "unknown")
            try:
                metrics = _instantiate_ragas_metrics(
                    candidate["llm"],
                    candidate["embeddings"],
                    include_reference=include_reference,
                )
                metric_keys = [metric_key for metric_key, _ in metrics]
                metric_values = await asyncio.wait_for(
                    asyncio.gather(
                        *[
                            _evaluate_metric(
                                metric_key,
                                metric,
                                user_query=user_query,
                                bot_response=bot_response,
                                contexts=clean_contexts,
                                reference_answer=clean_reference,
                            )
                            for metric_key, metric in metrics
                        ]
                    ),
                    timeout=_RAGAS_CANDIDATE_TIMEOUT_SECONDS,
                )
                scores = dict(zip(metric_keys, metric_values))
                return {
                    "scores": scores,
                    "judge_provider": provider,
                    "judge_model": model,
                    "errors": errors,
                }
            except Exception as error:
                errors.append(
                    {
                        "provider": provider,
                        "model": model,
                        "error_type": error.__class__.__name__,
                        "message": sanitize_error_message(error),
                    }
                )
        summary = "; ".join(f"{item['provider']}: {item['error_type']}" for item in errors)
        raise RuntimeError(f"Mọi provider chấm Ragas đều thất bại ({summary}).")
    finally:
        for candidate in candidates:
            closer = candidate.get("close")
            if callable(closer):
                try:
                    maybe = closer()
                    if asyncio.iscoroutine(maybe):
                        await maybe
                except Exception:
                    pass


async def _score_ragas_metrics(
    user_query: str, context: List[str], bot_response: str
) -> dict[str, float]:
    """Score the reference-free public-chat metrics with Ragas 0.4.x."""
    outcome = await score_ragas_live(user_query, context, bot_response)
    return outcome["scores"]


@logfire.instrument(
    "Chạy đánh giá chất lượng Ragas proxy (LLM-as-a-judge)",
    extract_args=False,
)
@capture_provider_usage
async def run_llm_as_judge(
    user_query: str,
    context: List[str],
    bot_response: str,
    trace_id: str,
    *,
    force: bool = False,
) -> None:
    mode = getattr(settings, "RAGAS_EVALUATION_MODE", "off")
    if mode == "off" and not force:
        return
    if not context:
        logfire.warning("Không có context để đánh giá Ragas.", trace_id=trace_id)
        return
    if mode == "sample" and not force:
        sample_rate = getattr(settings, "RAGAS_SAMPLE_RATE", 0.1)
        if not is_sampled_for_ragas(trace_id, sample_rate):
            return

    try:
        scores = await _score_ragas_metrics(user_query, context, bot_response)
        from app.database import update_evaluation

        await update_evaluation(
            trace_id,
            faithfulness=scores["faithfulness"],
            answer_relevance=scores["answer_relevance"],
            status="ok",
            error=None,
            executed=True,
            provider_calls=current_provider_calls(),
        )
        logfire.info("Đánh giá Ragas proxy hoàn thành", trace_id=trace_id, metrics=scores)
    except Exception as error:
        safe_message = sanitize_error_message(error)
        logfire.error("Lỗi khi chạy Ragas evaluator: {error}", error=safe_message, trace_id=trace_id)
        try:
            from app.database import update_evaluation

            await update_evaluation(
                trace_id,
                faithfulness=None,
                answer_relevance=None,
                status="error",
                error={"error_type": error.__class__.__name__, "message": safe_message},
                executed=True,
                provider_calls=current_provider_calls(),
            )
        except Exception as db_error:
            logfire.error(
                "Lỗi khi ghi nhận trạng thái lỗi Ragas vào DB: {error}",
                error=sanitize_error_message(db_error),
                trace_id=trace_id,
            )
