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


def test_admin_audit_removes_na_request_column_and_humanizes_rows(monkeypatch) -> None:
    import app.api.routes as routes
    from datetime import datetime, timezone

    client = _admin_client(monkeypatch)
    monkeypatch.setattr(
        routes,
        "get_admin_audit_logs",
        AsyncMock(
            return_value=[
                {
                    "_id": "a1",
                    "timestamp": datetime(2026, 11, 24, 5, 29, 31, tzinfo=timezone.utc),
                    "administrator_user_id": "management-cli",
                    "action": "role_admin",
                    "target_type": "user",
                    "target_id": "621b2da6-1e56-4243-96ec-8c3edcbb4bdb",
                    "target_email": "admin.local@vietlex.local",
                    "request_id": "",
                },
                {
                    "_id": "a2",
                    "timestamp": datetime(2026, 11, 22, 6, 55, 44, tzinfo=timezone.utc),
                    "administrator_user_id": "4ae00827-2005-4b8e-b36b-8c9ee6f6ce1e",
                    "administrator_email": "admin@vietlex.vn",
                    "action": "sessions_revoked",
                    "target_type": "user",
                    "target_id": "5fd94bb3-e668-4f6f-804b-e56549966830",
                    "target_email": "user@example.com",
                    "request_id": "",
                },
                {
                    "_id": "a3",
                    "timestamp": "2026-11-22 06:55:26.285000",
                    "administrator_user_id": "4ae00827-2005-4b8e-b36b-8c9ee6f6ce1e",
                    "action": "account_disabled",
                    "target_type": "user",
                    "target_id": "5a4ef65d-5b8c-428e-a7d0-a5d0e76a6bee",
                    "request_id": "",
                },
            ]
        ),
    )

    resp = client.get("/admin/audit")
    assert resp.status_code == 200
    html = resp.text
    assert "Mã yêu cầu" not in html
    assert ">N/A<" not in html
    assert "Hệ thống (CLI)" in html
    assert "admin@vietlex.vn" in html
    assert "Tài khoản: admin.local@vietlex.local" in html
    assert "Tài khoản: user@example.com" in html
    assert "Cấp quyền quản trị" in html
    assert "Thu hồi phiên đăng nhập" in html
    assert "Vô hiệu hóa tài khoản" in html
    assert "4ae00827…" in html
    _assert_csp_clean(html)


def test_get_admin_audit_logs_batches_email_lookup_and_degrades_gracefully(monkeypatch) -> None:
    import asyncio
    import app.database as database

    class _FakeCursor:
        def __init__(self, rows):
            self._rows = rows

        def sort(self, *_args, **_kwargs):
            return self

        def skip(self, *_args, **_kwargs):
            return self

        def limit(self, *_args, **_kwargs):
            return self

        async def to_list(self, length=None):
            return self._rows[:length]

    sample_logs = [
        {
            "_id": "log-1",
            "administrator_user_id": "admin-uuid-1",
            "action": "role_admin",
            "target_type": "user",
            "target_id": "user-uuid-1",
        },
        {
            "_id": "log-2",
            "administrator_user_id": "management-cli",
            "action": "role_admin",
            "target_type": "user",
            "target_id": "user-uuid-2",
        },
    ]

    user_queries: list[dict] = []

    class _FakeUsers:
        def find(self, query, _proj=None):
            user_queries.append(query)
            return _FakeCursor(
                [
                    {"_id": "admin-uuid-1", "email": "admin@vietlex.vn"},
                    {"_id": "user-uuid-1", "email": "one@vietlex.vn"},
                ]
            )

    monkeypatch.setattr(
        database,
        "get_db",
        lambda: SimpleNamespace(
            admin_audit_logs=SimpleNamespace(find=lambda *_a, **_kw: _FakeCursor(sample_logs)),
            users=_FakeUsers(),
        ),
    )

    enriched = asyncio.run(database.get_admin_audit_logs(limit=10, skip=0, strict=True))
    assert len(user_queries) == 1
    assert set(user_queries[0]["_id"]["$in"]) == {"admin-uuid-1", "user-uuid-1", "user-uuid-2"}
    assert enriched[0]["administrator_email"] == "admin@vietlex.vn"
    assert enriched[0]["target_email"] == "one@vietlex.vn"
    assert "administrator_email" not in enriched[1]

    class _BrokenUsers:
        def find(self, *_args, **_kwargs):
            raise RuntimeError("users collection unavailable")

    monkeypatch.setattr(
        database,
        "get_db",
        lambda: SimpleNamespace(
            admin_audit_logs=SimpleNamespace(find=lambda *_a, **_kw: _FakeCursor(sample_logs)),
            users=_BrokenUsers(),
        ),
    )
    fallback = asyncio.run(database.get_admin_audit_logs(limit=10, skip=0, strict=True))
    assert len(fallback) == 2
    assert "administrator_email" not in fallback[0]
