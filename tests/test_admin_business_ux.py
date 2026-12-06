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


def test_feedback_preserves_assignee_email_and_return_status_and_inventory_query(monkeypatch) -> None:
    import asyncio
    import app.api.product_quality_routes as quality_routes
    import app.database as database
    from app.api.dependencies import verify_csrf
    from app.services.admin_observability import admin_query, present_interaction

    raw = {
        "_id": "fb-1",
        "trace_id": "fb-1",
        "user_query": "Liên hệ tôi@example.com để hỏi luật?",
        "bot_response": "Trả lời test.",
        "feedback": {
            "rating": "down",
            "triage": {
                "status": "investigating",
                "category": "wrong_citation",
                "assignee": "qa.admin@vietlex.local",
                "note": "Ghi chú admin@vietlex.local",
                "version": 1,
                "history": [
                    {
                        "status": "investigating",
                        "assignee": "qa.admin@vietlex.local",
                        "note": "Note admin@vietlex.local",
                        "reviewed_at": "2026-11-24T14:45:33.672758+00:00",
                    }
                ],
            },
        },
    }
    presented = present_interaction(raw)
    assert presented["feedback"]["triage"]["assignee"] == "qa.admin@vietlex.local"
    assert "[EMAIL_ĐÃ_ẨN]" in presented["feedback"]["triage"]["note"]
    assert presented["feedback"]["triage"]["history"][0]["assignee"] == "qa.admin@vietlex.local"

    q_open = admin_query(feedback="down", triage_status="open", search_query="test")
    assert "$and" in q_open

    client = _admin_client(monkeypatch)
    client.app.dependency_overrides[verify_csrf] = lambda: "valid"
    monkeypatch.setattr(quality_routes, "get_admin_logs", AsyncMock(return_value=[raw]))
    page = client.get("/admin/feedback?triage_status=investigating")
    assert page.status_code == 200
    assert 'name="return_status" value="investigating"' in page.text
    assert "— Chọn loại vấn đề —" in page.text
    assert "2026-11-24 14:45 UTC · Đang điều tra · qa.admin@vietlex.local" in page.text
    _assert_csp_clean(page.text)

    monkeypatch.setattr(quality_routes, "get_interaction", AsyncMock(return_value=raw))
    monkeypatch.setattr(quality_routes, "save_feedback_triage", AsyncMock(return_value=True))
    post_resp = client.post(
        "/admin/feedback/fb-1",
        data={
            "csrf_token": "valid",
            "category": "wrong_citation",
            "status": "resolved",
            "revision": "1",
            "assignee": "qa.admin@vietlex.local",
            "note": "Fixed",
            "return_status": "investigating",
        },
        follow_redirects=False,
    )
    assert post_resp.status_code == 303
    assert post_resp.headers["location"] == "/admin/feedback?triage_status=investigating"

    # Inventory count strictly counts 'open' or unset triage status, matching ?triage_status=open
    eval_queries = []

    class _CountingColl:
        def __init__(self, name):
            self.name = name

        async def count_documents(self, q):
            if self.name == "evaluation_logs":
                eval_queries.append(q)
            return 1

    monkeypatch.setattr(
        database,
        "get_db",
        lambda: SimpleNamespace(
            users=_CountingColl("users"),
            auth_sessions=_CountingColl("auth_sessions"),
            chat_sessions=_CountingColl("chat_sessions"),
            research_workspaces=_CountingColl("research_workspaces"),
            evaluation_logs=_CountingColl("evaluation_logs"),
            legal_effect_registry=_CountingColl("legal_effect_registry"),
        ),
    )
    inv = asyncio.run(database.get_admin_inventory())
    assert inv["status"] == "available"
    assert len(eval_queries) == 1
    assert "$or" in eval_queries[0]
    assert {"feedback.triage.status": "open"} in eval_queries[0]["$or"]


def test_admin_users_hides_disable_on_active_admin_and_localizes_409_and_expiry(monkeypatch) -> None:
    import app.api.routes as routes
    from app.api.dependencies import verify_csrf
    from datetime import datetime, timedelta, timezone

    client = _admin_client(monkeypatch)
    client.app.dependency_overrides[verify_csrf] = lambda: "valid"
    exp = datetime(2026, 11, 25, 14, 0, tzinfo=timezone.utc)
    monkeypatch.setattr(
        routes,
        "list_users",
        AsyncMock(
            return_value=[
                {
                    "_id": "admin-2",
                    "email": "temp.admin@vietlex.local",
                    "status": "active",
                    "role": "admin",
                    "email_verified": True,
                    "created_at": exp - timedelta(hours=24),
                    "last_login": None,
                    "active_session_count": 1,
                    "expires_at": exp,
                },
                {
                    "_id": "user-2",
                    "email": "qa.user@vietlex.local",
                    "status": "active",
                    "role": "user",
                    "email_verified": True,
                    "created_at": exp - timedelta(hours=24),
                    "last_login": exp - timedelta(hours=2),
                    "active_session_count": 0,
                },
            ]
        ),
    )

    resp = client.get("/admin/users?search=vietlex.local")
    assert resp.status_code == 200
    html = resp.text
    assert '/admin/users/admin-2/status' not in html
    assert "Hạ quyền trước khi khóa" in html
    assert '/admin/users/user-2/status' in html
    assert "Hạn: 25/11/2026 14:00 UTC" in html
    assert "Quản trị viên" in html and "Người dùng" in html
    assert "Chưa đăng nhập" in html
    assert "thu hồi toàn bộ phiên đăng nhập" in html
    assert 'name="next_query" value="?search=vietlex.local"' in html
    _assert_csp_clean(html)

    monkeypatch.setattr(
        routes,
        "set_user_status",
        AsyncMock(side_effect=ValueError("administrator accounts must be demoted with the management command before disabling")),
    )
    monkeypatch.setattr(routes, "write_admin_audit", AsyncMock())
    blocked = client.post(
        "/admin/users/admin-2/status",
        data={"csrf_token": "valid", "account_status": "disabled"},
    )
    assert blocked.status_code == 409
    assert "Cần hạ tài khoản quản trị viên về người dùng thường trước khi vô hiệu hóa." in blocked.json()["detail"]

    monkeypatch.setattr(routes, "set_user_status", AsyncMock(return_value=True))
    kept_filter = client.post(
        "/admin/users/user-2/status",
        data={"csrf_token": "valid", "account_status": "disabled", "next_query": "?search=qa.user"},
        follow_redirects=False,
    )
    assert kept_filter.status_code == 303
    assert kept_filter.headers["location"] == "/admin/users?search=qa.user"


def test_admin_details_evaluations_and_audit_fixes(monkeypatch) -> None:
    import app.api.evaluation_lab_routes as eval_routes
    import app.api.routes as routes

    client = _admin_client(monkeypatch)
    monkeypatch.setattr(
        routes,
        "get_interaction",
        AsyncMock(
            return_value={
                "trace_id": "trace-none-ms",
                "user_query": "Câu hỏi test?",
                "bot_response": "Trả lời",
                "contexts": [],
                "metrics": {
                    "llm_calls": [{"provider": "gemini", "model": "gemini-2.5-flash", "latency_ms": None}],
                    "external_calls": [{"provider": "tavily", "model": "search", "latency_ms": None}],
                    "request_status": "ok",
                },
            }
        ),
    )
    detail_resp = client.get("/admin/details/trace-none-ms")
    assert detail_resp.status_code == 200
    assert "None ms" not in detail_resp.text
    _assert_csp_clean(detail_resp.text)

    # /admin/evaluations keeps archive <details open> when ?case= or ?run= present and links trace_id
    eval_client = TestClient(FastAPI())
    eval_client.app.include_router(eval_routes.router)
    eval_client.app.dependency_overrides[require_admin] = lambda: {"_id": "a1", "role": "admin"}
    monkeypatch.setattr(
        eval_routes,
        "_load_recent_live_logs",
        AsyncMock(
            return_value=[
                {
                    "trace_id": "trace-live-99",
                    "timestamp_text": "24/11/2026 15:00 UTC",
                    "user_query": "Hỏi đáp?",
                    "observed_provider": "vertex_ai",
                    "observed_model": "gemini-3.5-flash",
                    "context_count": 3,
                    "faithfulness": None,
                    "answer_relevance": None,
                    "ragas_status": "disabled",
                }
            ]
        ),
    )
    monkeypatch.setattr(eval_routes, "_available_runs", lambda: ["answer-golden50-v4-remediated-20261118"])
    monkeypatch.setattr(
        eval_routes,
        "load_evaluation_lab",
        lambda *_a, **_kw: {
            "status": "available",
            "run_kind": "answer",
            "displayed_count": 1,
            "record_count": 1,
            "truncated": False,
            "status_counts": {"ok": 1},
            "quality_gate": {"passed": True},
            "provenance": {"run_id": "r1"},
            "boundary": "b",
            "deterministic_metrics": {},
            "ragas_metrics": {},
            "cases": [{"case_id": "case_001", "status": "ok", "question": "Q1"}],
            "case": None,
        },
    )
    eval_page = eval_client.get("/admin/evaluations?case=case_001")
    assert eval_page.status_code == 200
    assert '<details class="admin-section" open>' in eval_page.text
    assert 'href="/admin/details/trace-live-99"' in eval_page.text
    _assert_csp_clean(eval_page.text)

    # /admin/audit forwards action filter when specified
    audit_mock = AsyncMock(return_value=[])
    monkeypatch.setattr(routes, "get_admin_audit_logs", audit_mock)
    audit_resp = client.get("/admin/audit?action=feedback_triaged")
    assert audit_resp.status_code == 200
    assert audit_mock.await_args.kwargs["action"] == "feedback_triaged"
    _assert_csp_clean(audit_resp.text)


def test_admin_console_localizes_statuses_timestamps_feedback_and_danger_confirm():
    from datetime import datetime, timezone
    from jinja2 import Environment, FileSystemLoader, select_autoescape
    from starlette.requests import Request

    env = Environment(loader=FileSystemLoader("app/templates"), autoescape=select_autoescape())
    req = Request({"type": "http", "method": "GET", "path": "/admin", "headers": [], "query_string": b""})
    base_ctx = {"request": req, "csrf_token": "csrf-tok", "filters": {"request_status": "", "ragas_status": "", "search_query": "", "feedback": "", "start_date": "", "end_date": "", "provider": "", "model": "", "user_id": "", "session_id": "", "cache_hit": None}, "limit": 25, "export_url": "/admin/export"}

    admin_html = env.get_template("admin.html").render(
        **base_ctx,
        inventory={"status": "available", "active_users": 3, "workspaces": 2, "conversations": 5, "open_negative_feedback": 0, "published_legal_events": 0},
        stats={"status": "available", "total_queries": 2, "total_feedback_count": 0, "positive_feedback_count": 0, "technical_error_count": 0, "latency": {"avg": 0.5, "count": 2}, "daily": [], "providers": [], "token_usage": {}},
        logs=[
            {"trace_id": "t-partial", "user_query": "So sánh", "timestamp": datetime(2026, 12, 6, 15, 30, tzinfo=timezone.utc), "metrics": {"request_status": "model_comparison_partial", "observed_model": "gemini-2.5-flash"}, "feedback": {}},
            {"trace_id": "t-blocked", "user_query": "Chặn", "timestamp": datetime(2026, 12, 6, 15, 31, tzinfo=timezone.utc), "metrics": {"request_status": "blocked_output", "observed_model": "none"}, "feedback": {}},
        ],
    )
    assert "Tài khoản đang hoạt động" in admin_html
    assert "So sánh mô hình (một phần)" in admin_html
    assert "Chặn đầu ra an toàn" in admin_html
    _assert_csp_clean(admin_html)

    logs_html = env.get_template("admin_logs.html").render(
        logs=[
            {"trace_id": "t-ret", "user_query": "Nguồn", "timestamp": datetime(2026, 12, 6, 15, 30, tzinfo=timezone.utc), "cached": False, "stored_context_count": 2, "usage": {"total_token_count": 100, "measured_calls": 1, "calls": 1}, "metrics": {"request_status": "retained_source_ok", "observed_provider": "vertex_ai", "observed_model": "gemini-2.5-flash", "latency": {"t_total": 0.4}, "ragas_status": "disabled"}, "feedback": {}},
            {"trace_id": "t-cache", "user_query": "Đệm", "timestamp": datetime(2026, 12, 6, 15, 31, tzinfo=timezone.utc), "cached": True, "stored_context_count": 1, "usage": {"total_token_count": None, "measured_calls": 0, "calls": 0}, "metrics": {"request_status": "cache_hit", "observed_provider": "none", "observed_model": "none", "latency": {"t_total": 0.05}, "ragas_status": "off"}, "feedback": {}},
        ],
        skip=0,
        previous_url="",
        next_url="",
    )
    assert "Phân tích nguồn đã lưu" in logs_html
    assert "Từ bộ nhớ đệm" in logs_html

    details_html = env.get_template("admin_details.html").render(
        request=req,
        log={
            "trace_id": "trace-det",
            "user_query": "Q",
            "bot_response": "A",
            "timestamp": datetime(2026, 12, 6, 15, 30, tzinfo=timezone.utc),
            "metrics": {"request_status": "ok", "ragas_status": "disabled"},
            "calls": [
                {"use_case": "answer", "provider": "google_vertex_ai", "model": "gemini-2.5-flash", "success": True},
                {"use_case": "guardrail", "provider": "groq", "model": "llama-3.3", "success": True},
            ],
            "retrieval_trace": {"candidate_counts": {"pinecone_hits": 12, "final_evidence_chunks": 3}},
            "code_evaluation": {"timings": [], "checks": [{"label": "Độ chính xác", "meaning": "m", "status": "UNKNOWN", "value": "Chưa có chuẩn"}], "limitations": []},
            "context_views": [],
        },
    )
    assert "Trả lời hỏi đáp" in details_html
    assert "Kiểm duyệt an toàn" in details_html
    assert "Vertex AI" in details_html
    assert "Ứng viên Pinecone" in details_html
    assert "Ngữ cảnh cuối" in details_html
    assert "Chưa bật (disabled)" in details_html
    assert "UNKNOWN · Chưa có chuẩn" in details_html
    _assert_csp_clean(details_html)

    filters_html = env.get_template("admin_filters.html").render(**base_ctx)
    assert '<select name="request_status">' in filters_html
    assert '<option value="cache_hit"' in filters_html
    assert '<select name="ragas_status">' in filters_html
    assert '<option value="off"' in filters_html

    users_html = env.get_template("admin_users.html").render(
        current_admin={"_id": "a1"},
        csrf_token="csrf-tok",
        users=[
            {"_id": "u1", "email": "u1@test.local", "status": "active", "role": "user", "email_verified": True, "active_session_count": 1},
            {"_id": "u2", "email": "u2@test.local", "status": "disabled", "role": "admin", "email_verified": True, "active_session_count": 0},
        ],
    )
    assert 'data-confirm-tone="danger"' in users_html
    assert "Cấp quyền quản trị" in users_html
    assert "Hạ về người dùng" in users_html
    assert "Kích hoạt lại" in users_html

    reg_html = env.get_template("admin_legal_registry.html").render(
        request=req,
        csrf_token="csrf-tok",
        workspace_id="w1",
        pending=[{"workspace_title": "HS", "workspace_id": "w1", "analysis_id": "an1", "reviewed_at": "2026-12-06T15:30:45.123456+00:00", "result": {"assertions": []}}],
        rows=[{"_id": "r1", "state": "withdrawn", "published_at": "2026-12-06T15:30:45.123456+00:00", "reviewer_id": "a1", "published_by": "a1", "assertions": [], "withdrawal": {"actor": "a1", "at": "2026-12-06T16:45:00+00:00", "reason": "Hết hiệu lực"}}],
        skip=0,
        has_next=False,
    )
    assert "06/12/2026 15:30 UTC" in reg_html
    assert "15:30:45.123456+00:00" not in reg_html

    fb_html = env.get_template("admin_feedback_queue.html").render(
        request=req,
        csrf_token="csrf-tok",
        triage_status="open",
        rows=[{"trace_id": "tf1", "user_query": "Q", "bot_response": "**Kết luận** quan trọng", "feedback": {"triage": {"status": "open"}}}],
        skip=0,
        has_next=False,
    )
    assert "Kết luận quan trọng" in fb_html
    assert "**Kết luận**" not in fb_html
    _assert_csp_clean(fb_html)

