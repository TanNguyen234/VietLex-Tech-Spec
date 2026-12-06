from __future__ import annotations

import asyncio
from datetime import datetime, timezone
from html.parser import HTMLParser
from types import SimpleNamespace
from unittest.mock import AsyncMock

from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.api import evaluation_lab_routes as eval_routes
from app.api.dependencies import require_admin
from app.services import evaluator


class _StrictCspHtmlChecker(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.violations: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        for name, _ in attrs:
            lowered = name.lower()
            if lowered == "style" or lowered.startswith("on"):
                self.violations.append(f"<{tag} {name}=...>")
        if tag.lower() == "script":
            attr_names = {name.lower() for name, _ in attrs}
            if "src" not in attr_names:
                self.violations.append("<script> without src")


def _assert_csp_clean(html: str) -> None:
    parser = _StrictCspHtmlChecker()
    parser.feed(html)
    assert parser.violations == [], f"CSP violations found: {parser.violations}"


def _build_eval_client(monkeypatch) -> TestClient:
    app = FastAPI()
    app.include_router(eval_routes.router)
    app.dependency_overrides[require_admin] = lambda: {
        "_id": "admin-1",
        "email": "admin@vietlex.local",
        "role": "admin",
    }
    monkeypatch.setattr(eval_routes.limiter, "enabled", False)
    return TestClient(app)


def test_normalize_omnigate_base_url() -> None:
    fn = evaluator._normalize_omnigate_base_url
    assert fn("https://omni-getway.vercel.app") == "https://omni-getway.vercel.app/v1"
    assert fn("https://omni-getway.vercel.app/") == "https://omni-getway.vercel.app/v1"
    assert fn("https://omni-getway.vercel.app/v1") == "https://omni-getway.vercel.app/v1"
    assert fn("https://omni-getway.vercel.app/v1/") == "https://omni-getway.vercel.app/v1"
    assert fn("  ") == ""


def test_score_ragas_live_cascades_and_supports_optional_reference(monkeypatch) -> None:
    calls: list[tuple[str, bool]] = []

    class _FailingMetric:
        def __init__(self, *args, **kwargs) -> None:
            pass

        async def ascore(self, **kwargs):
            raise RuntimeError("401 Invalid or missing gateway API key")

    class _WorkingMetric:
        def __init__(self, key: str, value: float) -> None:
            self._key = key
            self._value = value

        async def ascore(self, **kwargs):
            return SimpleNamespace(value=self._value)

    async def fake_build_candidates(*, force: bool = False):
        return [
            {
                "provider": "omnigate",
                "model": "legal-core-model",
                "llm": object(),
                "embeddings": object(),
                "close": AsyncMock(),
            },
            {
                "provider": "vertex_ai",
                "model": "gemini-3.5-flash",
                "llm": object(),
                "embeddings": object(),
                "close": AsyncMock(),
            },
        ]

    monkeypatch.setattr(evaluator, "_build_ragas_candidates", fake_build_candidates)

    def fake_metric_set(llm, embeddings, *, include_reference: bool):
        provider_tag = "fail" if calls.count(("pick", include_reference)) == 0 else "ok"
        calls.append(("pick", include_reference))
        if provider_tag == "fail":
            return [("faithfulness", _FailingMetric())]
        metrics = [
            ("faithfulness", _WorkingMetric("faithfulness", 0.91)),
            ("answer_relevance", _WorkingMetric("answer_relevance", 0.87)),
        ]
        if include_reference:
            metrics.extend(
                [
                    ("answer_accuracy", _WorkingMetric("answer_accuracy", 0.88)),
                    ("context_precision", _WorkingMetric("context_precision", 0.85)),
                    ("context_recall", _WorkingMetric("context_recall", 0.90)),
                ]
            )
        return metrics

    monkeypatch.setattr(evaluator, "_instantiate_ragas_metrics", fake_metric_set)

    # Without reference_answer: 2 metrics
    calls.clear()
    res_two = asyncio.run(
        evaluator.score_ragas_live(
            "Thử việc tối đa bao lâu?",
            ["Điều 25 Bộ luật Lao động 2019: không quá 60 ngày đối với công việc có chức danh nghề nghiệp cần trình độ cao đẳng trở lên."],
            "Theo Điều 25 Bộ luật Lao động 2019, thời gian thử việc tối đa 60 ngày.",
        )
    )
    assert res_two["judge_provider"] == "vertex_ai"
    assert res_two["judge_model"] == "gemini-3.5-flash"
    assert res_two["scores"] == {"faithfulness": 0.91, "answer_relevance": 0.87}
    assert len(res_two["errors"]) == 1

    # With reference_answer: all 5 metrics
    calls.clear()
    res_five = asyncio.run(
        evaluator.score_ragas_live(
            "Thử việc tối đa bao lâu?",
            ["Điều 25 Bộ luật Lao động 2019: không quá 60 ngày."],
            "Tối đa 60 ngày.",
            reference_answer="Không quá 60 ngày theo Điều 25 Bộ luật Lao động 2019.",
        )
    )
    assert set(res_five["scores"].keys()) == {
        "faithfulness",
        "answer_relevance",
        "answer_accuracy",
        "context_precision",
        "context_recall",
    }
    assert res_five["scores"]["context_recall"] == 0.90


def test_evaluation_lab_defaults_to_v4_and_renders_live_sections_safely(monkeypatch) -> None:
    app = FastAPI()
    app.include_router(eval_routes.router)
    app.dependency_overrides[require_admin] = lambda: {
        "_id": "admin-1",
        "email": "admin@vietlex.local",
        "role": "admin",
    }
    monkeypatch.setattr(eval_routes.limiter, "enabled", False)
    client = TestClient(app)

    # Public page defaults to V4 and survives without MongoDB lifespan
    public_resp = client.get("/evaluation-lab")
    assert public_resp.status_code == 200
    assert 'value="answer-golden50-v4-remediated-20261118" selected' in public_resp.text
    assert "Nhật ký tương tác trực tiếp" not in public_resp.text
    _assert_csp_clean(public_resp.text)

    # Admin page shows Live Test Runner + Live MongoDB logs table & sets CSRF cookie
    monkeypatch.setattr(
        eval_routes,
        "_load_recent_live_logs",
        AsyncMock(
            return_value=[
                {
                    "trace_id": "trace-live-1",
                    "timestamp": datetime(2026, 11, 22, 6, 30, tzinfo=timezone.utc),
                    "user_query": "Hợp đồng thử việc tối đa bao nhiêu ngày?",
                    "observed_provider": "vertex_ai",
                    "observed_model": "gemini-3.5-flash",
                    "faithfulness": 0.92,
                    "answer_relevance": 0.89,
                    "ragas_status": "ok",
                }
            ]
        ),
    )
    admin_resp = client.get("/admin/evaluations")
    assert admin_resp.status_code == 200
    assert "Nhật ký tương tác trực tiếp" in admin_resp.text
    assert "data-eval-live-run" in admin_resp.text
    assert "trace-live-1" in admin_resp.text
    assert 'data-eval-score-trace="trace-live-1"' in admin_resp.text
    assert "csrf_token" in admin_resp.cookies
    _assert_csp_clean(admin_resp.text)


def test_admin_score_trace_enforces_admin_and_csrf_and_scores(monkeypatch) -> None:
    app = FastAPI()
    app.include_router(eval_routes.router)
    monkeypatch.setattr(eval_routes.limiter, "enabled", False)
    client = TestClient(app)

    # Without admin auth -> 401
    unauth = client.post("/admin/evaluations/score/trace-1", data={"csrf_token": "tok"})
    assert unauth.status_code in (401, 303)

    # With admin, missing CSRF -> 403
    app.dependency_overrides[require_admin] = lambda: {"_id": "admin-1", "role": "admin"}
    bad_csrf = client.post("/admin/evaluations/score/trace-1", data={"csrf_token": "wrong"})
    assert bad_csrf.status_code == 403

    # Happy path
    monkeypatch.setattr(
        eval_routes,
        "get_interaction",
        AsyncMock(
            return_value={
                "_id": "trace-1",
                "trace_id": "trace-1",
                "user_query": "Quy định về thời gian thử việc?",
                "bot_response": "Tối đa 60 ngày theo Điều 25 BLLĐ 2019.",
                "contexts": ["Điều 25 BLLĐ 2019..."],
                "metrics": {},
            }
        ),
    )
    score_mock = AsyncMock(
        return_value={
            "scores": {"faithfulness": 0.94, "answer_relevance": 0.91},
            "judge_provider": "gemini",
            "judge_model": "gemini-2.5-flash",
            "errors": [],
        }
    )
    update_mock = AsyncMock(return_value=True)
    monkeypatch.setattr(eval_routes, "_score_ragas_live", score_mock)
    monkeypatch.setattr(eval_routes, "update_evaluation", update_mock)

    token = "a" * 64
    client.cookies.set("csrf_token", token)
    ok = client.post("/admin/evaluations/score/trace-1", data={"csrf_token": token})
    assert ok.status_code == 200
    payload = ok.json()
    assert payload["trace_id"] == "trace-1"
    assert payload["ragas_scores"]["faithfulness"] == 0.94
    assert payload["ragas_scores"]["answer_relevance"] == 0.91
    assert payload["judge_provider"] == "gemini"
    update_mock.assert_awaited_once()


def test_admin_live_run_runs_rag_and_scores_five_metrics(monkeypatch) -> None:
    from dataclasses import dataclass

    @dataclass
    class _StageTrace:
        stage: str = "qdrant"
        count: int = 1

    client = _build_eval_client(monkeypatch)

    monkeypatch.setattr(
        eval_routes,
        "_run_advanced_rag",
        AsyncMock(
            return_value=(
                "Theo Điều 25 Bộ luật Lao động 2019, thời gian thử việc tối đa 60 ngày.",
                ["Điều 25 Bộ luật Lao động 2019: Không quá 60 ngày."],
                {
                    "t_total": 1.25,
                    "observed_provider": "google_vertex_ai",
                    "observed_model": "gemini-3.5-flash",
                    "provider_usage": {},
                    "retrieval_diagnostics": {"trace": [_StageTrace()]},
                },
            )
        ),
    )
    monkeypatch.setattr(eval_routes, "log_interaction", AsyncMock(return_value={"_id": "new"}))
    monkeypatch.setattr(eval_routes, "update_evaluation", AsyncMock(return_value=True))
    monkeypatch.setattr(
        eval_routes,
        "_score_ragas_live",
        AsyncMock(
            return_value={
                "scores": {
                    "faithfulness": 0.95,
                    "answer_relevance": 0.93,
                    "answer_accuracy": 0.92,
                    "context_precision": 0.89,
                    "context_recall": 0.94,
                },
                "judge_provider": "vertex_ai",
                "judge_model": "gemini-3.5-flash",
                "errors": [],
            }
        ),
    )

    token = "b" * 64
    client.cookies.set("csrf_token", token)
    resp = client.post(
        "/admin/evaluations/live-run",
        data={
            "csrf_token": token,
            "query": "Thời gian thử việc tối đa là bao lâu?",
            "reference_answer": "Không quá 60 ngày theo Điều 25 BLLĐ 2019.",
        },
    )
    assert resp.status_code == 200
    body = resp.json()
    assert "60 ngày" in body["answer"]
    assert len(body["contexts"]) == 1
    assert set(body["ragas_scores"].keys()) == {
        "faithfulness",
        "answer_relevance",
        "answer_accuracy",
        "context_precision",
        "context_recall",
    }
    assert body["judge_provider"] == "vertex_ai"


def test_score_ragas_live_times_out_hanging_candidate_and_falls_back(monkeypatch) -> None:
    class _HangingMetric:
        async def ascore(self, **kwargs):
            await asyncio.sleep(5)
            return SimpleNamespace(value=0.5)

    class _OkMetric:
        def __init__(self, value: float) -> None:
            self._value = value

        async def ascore(self, **kwargs):
            return SimpleNamespace(value=self._value)

    async def fake_build_candidates(*, force: bool = False):
        return [
            {"provider": "hanging_gw", "model": "slow", "llm": "hang", "embeddings": object(), "close": None},
            {"provider": "vertex_ai", "model": "gemini-3.5-flash", "llm": "ok", "embeddings": object(), "close": None},
        ]

    monkeypatch.setattr(evaluator, "_RAGAS_CANDIDATE_TIMEOUT_SECONDS", 0.05)
    monkeypatch.setattr(evaluator, "_build_ragas_candidates", fake_build_candidates)
    monkeypatch.setattr(
        evaluator,
        "_instantiate_ragas_metrics",
        lambda llm, emb, *, include_reference: (
            [("faithfulness", _HangingMetric())]
            if llm == "hang"
            else [("faithfulness", _OkMetric(0.95)), ("answer_relevance", _OkMetric(0.91))]
        ),
    )

    outcome = asyncio.run(evaluator.score_ragas_live("Câu hỏi?", ["Điều 13."], "Trả lời."))
    assert outcome["judge_provider"] == "vertex_ai"
    assert outcome["scores"] == {"faithfulness": 0.95, "answer_relevance": 0.91}
    assert outcome["errors"][0]["error_type"] == "TimeoutError"


def test_build_ragas_candidates_prioritizes_vertex_ai_before_gateway(monkeypatch) -> None:
    monkeypatch.setattr(evaluator.settings, "USE_LEGACY_FREE_PIPELINE", False)
    monkeypatch.setattr(evaluator.settings, "GOOGLE_CLOUD_PROJECT", "proj-1")
    monkeypatch.setattr(evaluator.settings, "GEMINI_API_KEY", "gem-key")
    monkeypatch.setattr(evaluator.settings, "OMNIGATE_BASE_URL", "https://gateway.example.com")
    monkeypatch.setattr(evaluator.settings, "OMNIGATE_API_KEY", "omni-key")
    monkeypatch.setattr(evaluator.settings, "VERTEX_LLM_MODEL", "gemini-3.5-flash")

    import app.services.vertex_ai as vertex_mod

    monkeypatch.setattr(
        vertex_mod,
        "get_vertex_provider",
        lambda: SimpleNamespace(
            generate_structured=AsyncMock(),
            embed_query=AsyncMock(),
        ),
    )
    candidates = asyncio.run(evaluator._build_ragas_candidates(force=True))
    providers = [c["provider"] for c in candidates]
    assert providers == ["vertex_ai", "gemini", "omnigate"]
    for c in candidates:
        if callable(c.get("close")):
            asyncio.run(c["close"]())


def test_load_recent_live_logs_filters_empty_contexts_and_sets_count(monkeypatch) -> None:
    captured_queries: list[dict] = []

    class _FakeCursor:
        def __init__(self, rows):
            self._rows = rows

        def sort(self, *_args, **_kwargs):
            return self

        def limit(self, *_args, **_kwargs):
            return self

        async def to_list(self, length=None):
            return self._rows[:length]

    class _FakeEvalLogs:
        def find(self, query, _projection=None):
            captured_queries.append(query)
            return _FakeCursor(
                [
                    {
                        "_id": "blank-only",
                        "trace_id": "blank-only",
                        "timestamp": datetime(2026, 11, 24, 12, 0, tzinfo=timezone.utc),
                        "user_query": "Câu hỏi trắng",
                        "bot_response": "Trả lời",
                        "contexts": ["   ", ""],
                        "metrics": {"observed_provider": "vertex_ai", "observed_model": "gemini"},
                    },
                    {
                        "_id": "valid-qa",
                        "trace_id": "valid-qa",
                        "timestamp": datetime(2026, 11, 24, 12, 5, tzinfo=timezone.utc),
                        "user_query": "Điều kiện đăng ký kết hôn?",
                        "bot_response": "Theo Điều 8 Luật HNGĐ 2014...",
                        "contexts": ["Điều 8 Luật HNGĐ 2014...", "  ", "Điều 9 Luật HNGĐ 2014..."],
                        "metrics": {
                            "observed_provider": "vertex_ai",
                            "observed_model": "gemini-3.5-flash",
                            "ragas_status": "disabled",
                        },
                    },
                ]
            )

    monkeypatch.setattr(eval_routes, "is_stateless_development", lambda _s: False)
    monkeypatch.setattr(eval_routes, "get_db", lambda: SimpleNamespace(evaluation_logs=_FakeEvalLogs()))

    rows = asyncio.run(eval_routes._load_recent_live_logs(limit=10))
    assert captured_queries == [{"contexts.0": {"$exists": True}}]
    assert len(rows) == 1
    assert rows[0]["trace_id"] == "valid-qa"
    assert rows[0]["context_count"] == 2
    assert rows[0]["timestamp_text"] == "24/11/2026 12:05 UTC"


def test_admin_evaluations_hides_score_btn_for_zero_context_and_rejects_early(monkeypatch) -> None:
    client = _build_eval_client(monkeypatch)

    monkeypatch.setattr(
        eval_routes,
        "_load_recent_live_logs",
        AsyncMock(
            return_value=[
                {
                    "trace_id": "trace-no-ctx",
                    "timestamp_text": "24/11/2026 12:00 UTC",
                    "user_query": "Tổng hợp báo cáo nghiên cứu",
                    "observed_provider": "vertex_ai",
                    "observed_model": "gemini-3.5-flash",
                    "context_count": 0,
                    "faithfulness": None,
                    "answer_relevance": None,
                    "ragas_status": "disabled",
                },
                {
                    "trace_id": "trace-with-ctx",
                    "timestamp_text": "24/11/2026 12:05 UTC",
                    "user_query": "Quy định về hợp đồng thử việc?",
                    "observed_provider": "vertex_ai",
                    "observed_model": "gemini-3.5-flash",
                    "context_count": 4,
                    "faithfulness": None,
                    "answer_relevance": None,
                    "ragas_status": "disabled",
                },
            ]
        ),
    )

    page = client.get("/admin/evaluations")
    assert page.status_code == 200
    assert 'data-eval-score-trace="trace-no-ctx"' not in page.text
    assert "Không có nguồn luật" in page.text
    assert 'data-eval-score-trace="trace-with-ctx"' in page.text
    assert "4 đoạn luật" in page.text
    _assert_csp_clean(page.text)

    score_mock = AsyncMock()
    monkeypatch.setattr(eval_routes, "_score_ragas_live", score_mock)
    monkeypatch.setattr(
        eval_routes,
        "get_interaction",
        AsyncMock(
            return_value={
                "_id": "trace-no-ctx",
                "trace_id": "trace-no-ctx",
                "user_query": "Tổng hợp báo cáo nghiên cứu",
                "bot_response": "ok",
                "contexts": [],
                "metrics": {},
            }
        ),
    )
    token = page.cookies["csrf_token"]
    resp = client.post("/admin/evaluations/score/trace-no-ctx", data={"csrf_token": token})
    assert resp.status_code == 422
    assert "không có đoạn văn bản luật trích xuất" in resp.json()["detail"]
    score_mock.assert_not_awaited()
