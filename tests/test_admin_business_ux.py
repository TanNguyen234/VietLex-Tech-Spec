from __future__ import annotations

from html.parser import HTMLParser
from types import SimpleNamespace
from unittest.mock import AsyncMock

from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.api.dependencies import require_admin
from app.rate_limit import limiter


class _CspGuardParser(HTMLParser):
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
    parser = _CspGuardParser()
    parser.feed(html)
    assert parser.violations == [], f"CSP violations found: {parser.violations}"


def _admin_client(monkeypatch):
    import app.api.product_quality_routes as quality_routes
    import app.api.routes as routes

    limiter._storage.reset()
    app = FastAPI()
    app.state.limiter = limiter
    app.dependency_overrides[require_admin] = lambda: {
        "_id": "admin-1",
        "role": "admin",
        "status": "active",
    }
    monkeypatch.setattr(
        routes,
        "get_admin_stats",
        AsyncMock(
            return_value={
                "status": "available",
                "total_queries": 12,
                "cache_hit_rate": 25.0,
                "positive_feedback_rate": 75.0,
                "positive_feedback_count": 3,
                "total_feedback_count": 4,
                "technical_error_count": 2,
                "ragas_coverage_rate": 50.0,
                "token_usage": {
                    "total_token_count": 1200,
                    "total_token_count_coverage": 6,
                    "calls": 8,
                },
                "latency": {"avg": 1.45, "count": 12},
                "daily": [{"_id": "2026-11-24", "requests": 12}],
                "providers": [
                    {
                        "_id": {"provider": "vertex", "model": "gemini-2.5-flash"},
                        "requests": 9,
                        "avg_seconds": 1.35,
                    },
                    {
                        "_id": {"provider": "omnigate", "model": "legal-core-model"},
                        "requests": 3,
                        "avg_seconds": 1.75,
                    },
                ],
            }
        ),
    )
    monkeypatch.setattr(routes, "get_admin_logs", AsyncMock(return_value=[]))
    monkeypatch.setattr(
        routes,
        "get_admin_inventory",
        AsyncMock(
            return_value={
                "status": "available",
                "users": 10,
                "active_users": 8,
                "admins": 1,
                "verified_users": 7,
                "active_sessions": 4,
                "conversations": 15,
                "workspaces": 6,
                "open_negative_feedback": 5,
                "published_legal_events": 3,
            }
        ),
    )
    monkeypatch.setattr(
        routes,
        "build_readiness",
        AsyncMock(
            return_value={
                "status": "ready",
                "runtime": {"retrieval_backend": "vertex-qdrant-v3"},
                "checks": {
                    "mongodb": "ready",
                    "online_retrieval": "ready",
                    "supabase_documents": "ready",
                },
            }
        ),
    )
    app.include_router(routes.router)
    app.include_router(quality_routes.router)
    return TestClient(app)


def test_admin_sidebar_is_grouped_to_eight_business_items_and_overview_shows_action_queue(
    monkeypatch,
) -> None:
    client = _admin_client(monkeypatch)
    resp = client.get("/admin")
    assert resp.status_code == 200
    html = resp.text

    # Grouped 8-item business sidebar excludes legacy bloated links
    for removed in ('href="/admin/corpus"', 'href="/admin/usage"', 'href="/admin/providers"'):
        assert removed not in html
    for expected in (
        'href="/admin"',
        'href="/admin/feedback"',
        'href="/admin/legal-registry"',
        'href="/admin/requests"',
        'href="/admin/evaluations"',
        'href="/admin/users"',
        'href="/admin/system"',
        'href="/admin/audit"',
    ):
        assert expected in html
    assert "VẬN HÀNH &amp; PHÁP LÝ" in html
    assert "GIÁM SÁT &amp; KIỂM THỬ" in html
    assert "TÀI KHOẢN &amp; HỆ THỐNG" in html

    # Action queue & streamlined overview omit raw config dump
    assert "/admin/feedback?triage_status=open" in html
    assert "/admin/requests?request_status=technical_error" in html
    assert "Cấu hình vận hành (không phải đo lường trực tiếp)" not in html
    assert "6 hồ sơ · 15 hội thoại" in html
    _assert_csp_clean(html)


def test_feedback_queue_filters_by_triage_status(monkeypatch) -> None:
    import app.api.product_quality_routes as quality_routes

    client = _admin_client(monkeypatch)
    monkeypatch.setattr(
        quality_routes,
        "get_admin_logs",
        AsyncMock(
            return_value=[
                {
                    "_id": "trace-open",
                    "user_query": "Câu hỏi chưa xử lý",
                    "bot_response": "Trả lời cũ",
                    "feedback": {"rating": "down"},
                },
                {
                    "_id": "trace-resolved",
                    "user_query": "Câu hỏi đã xử lý",
                    "bot_response": "Trả lời đã sửa",
                    "feedback": {"rating": "down", "triage": {"status": "resolved"}},
                },
            ]
        ),
    )

    resp_open = client.get("/admin/feedback?triage_status=open")
    assert resp_open.status_code == 200
    assert "trace-open" in resp_open.text
    assert "trace-resolved" not in resp_open.text
    _assert_csp_clean(resp_open.text)


def test_admin_system_unifies_providers_db_metrics_and_serverless_parity(monkeypatch) -> None:
    from collections import deque
    import app.api.routes as routes
    from app.services import provider_runtime

    client = _admin_client(monkeypatch)
    monkeypatch.setattr(provider_runtime, "_events", deque())
    fake_settings = routes.settings.model_copy(
        update={
            "USE_LEGACY_FREE_PIPELINE": False,
            "OMNIGATE_API_KEY": "omni-configured",
            "LITELLM_MASTER_KEY": None,
            "SERVERLESS_ONLINE_ONLY": True,
            "REVIEWER_DEMO_MODE": True,
        }
    )
    monkeypatch.setattr(routes, "settings", fake_settings)

    resp = client.get("/admin/system")
    assert resp.status_code == 200
    html = resp.text
    assert "Cơ sở dữ liệu (MongoDB)" in html
    assert "Tìm kiếm vector (Qdrant)" in html
    assert "Có lưu lượt gọi trong DB" in html
    assert "UNKNOWN" not in html
    # Serverless mode suppresses misleading per-process RAM admission counter
    assert "Yêu cầu bị chặn tại cổng tiếp nhận" not in html
    _assert_csp_clean(html)


def test_corpus_health_summary_reads_real_supabase_count_without_fake_target(monkeypatch) -> None:
    import app.api.legal_routes as legal_routes
    from app.services.legal_browser import LegalBrowser, LegalBrowserBackendError, SupabaseLegalStore

    store = SupabaseLegalStore(
        url="https://example.supabase.co",
        publishable_key="sb_publishable_test",
        client=SimpleNamespace(
            headers={},
            head=lambda *_a, **_kw: SimpleNamespace(
                raise_for_status=lambda: None,
                headers={"content-range": "0-0/6541"},
            ),
        ),
    )
    browser = LegalBrowser(store=store, index=None)
    summary = browser.corpus_health_summary()
    assert summary["total_documents"] == 6541
    assert summary["backend"] == "Supabase online"

    monkeypatch.setattr(
        store,
        "count_documents",
        lambda: (_ for _ in ()).throw(LegalBrowserBackendError("down")),
    )
    degraded = browser.corpus_health_summary()
    assert degraded["total_documents"] is None

    # Offline/missing count no longer renders fake "518,255 (mục tiêu)" on /admin/corpus
    client = _admin_client(monkeypatch)
    monkeypatch.setattr(
        legal_routes,
        "browser",
        SimpleNamespace(quality_queue=lambda *args, **kwargs: [], corpus_health_summary=lambda: degraded),
    )
    resp = client.get("/admin/corpus")
    assert resp.status_code == 200
    assert "(mục tiêu)" not in resp.text
    _assert_csp_clean(resp.text)
