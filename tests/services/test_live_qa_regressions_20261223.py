from __future__ import annotations

import json
import re
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock

from fastapi import FastAPI
from fastapi.testclient import TestClient
from jinja2 import Environment, FileSystemLoader

APP_ROOT = Path(__file__).resolve().parents[2] / "app"


def _render_template(name: str, **ctx):
    env = Environment(loader=FileSystemLoader(APP_ROOT / "templates"), autoescape=True)
    return env.get_template(name).render(**ctx)


def test_f1_desktop_demo_notice_does_not_collapse_main_workspace():
    css = (APP_ROOT / "static" / "css" / "vietlex-redesign.css").read_text(encoding="utf-8")
    match = re.search(r"@media\s*\(min-width:\s*761px\)\s*\{(?P<body>.*?\n)\}", css, re.S)
    assert match is not None, "Expected @media (min-width:761px) block in vietlex-redesign.css"
    desktop_block = match.group("body")
    assert "body:has(> main.workspace)>.demo-notice" in desktop_block
    assert "flex:0 0 auto" in desktop_block
    assert "flex-basis:auto" in desktop_block


def test_f3_admin_score_trace_returns_vietnamese_503_when_ragas_missing(monkeypatch):
    from app.api import evaluation_lab_routes as routes
    from app.api.dependencies import require_admin, verify_csrf

    monkeypatch.setattr(
        routes,
        "get_interaction",
        AsyncMock(
            return_value={
                "trace_id": "trace-missing-dep",
                "user_query": "Thời gian thử việc?",
                "bot_response": "Tối đa 60 ngày.",
                "contexts": ["Điều 25 Bộ luật Lao động 2019: không quá 60 ngày."],
            }
        ),
    )

    async def _raise_missing(*_args, **_kwargs):
        raise ModuleNotFoundError("No module named 'openai'")

    monkeypatch.setattr(routes, "_score_ragas_live", _raise_missing)

    app = FastAPI()
    app.dependency_overrides[require_admin] = lambda: {"_id": "adm", "role": "admin"}
    app.dependency_overrides[verify_csrf] = lambda: "ok"
    app.include_router(routes.router)

    resp = TestClient(app).post("/admin/evaluations/score/trace-missing-dep")
    assert resp.status_code == 503
    detail = resp.json()["detail"]
    assert "No module named" not in resp.text
    assert "Ragas" in detail or "ragas" in detail
    assert "serverless" in detail.lower()


def test_f3_admin_live_run_sanitizes_missing_ragas_module(monkeypatch):
    from app.api import evaluation_lab_routes as routes
    from app.api.dependencies import require_admin, verify_csrf

    monkeypatch.setattr(
        routes,
        "_run_advanced_rag",
        AsyncMock(return_value=("Trả lời mẫu", ["Điều 25 BLLĐ 2019"], {"total_ms": 10})),
    )
    monkeypatch.setattr(routes, "log_interaction", AsyncMock())
    monkeypatch.setattr(routes, "update_evaluation", AsyncMock())

    async def _raise_missing(*_args, **_kwargs):
        raise ModuleNotFoundError("No module named 'openai'")

    monkeypatch.setattr(routes, "_score_ragas_live", _raise_missing)

    app = FastAPI()
    app.dependency_overrides[require_admin] = lambda: {"_id": "adm", "role": "admin"}
    app.dependency_overrides[verify_csrf] = lambda: "ok"
    app.include_router(routes.router)

    resp = TestClient(app).post(
        "/admin/evaluations/live-run",
        data={"query": "Thời gian thử việc tối đa bao lâu?"},
    )
    assert resp.status_code == 200
    body = resp.json()
    assert "No module named" not in body["ragas_error"]
    assert "serverless" in body["ragas_error"].lower()


def test_f3_admin_evaluations_hides_score_button_when_ragas_unavailable(monkeypatch, tmp_path):
    from app.api import evaluation_lab_routes as routes
    from app.api.dependencies import require_admin

    run = tmp_path / "run-1"
    run.mkdir()
    (run / "manifest.json").write_text('{"run_id":"run-1"}', encoding="utf-8")
    (run / "answer_results.json").write_text(
        json.dumps([{"case_id": "c1", "status": "ok", "metrics": {"token_f1": 0.5}}]),
        encoding="utf-8",
    )
    monkeypatch.setattr(routes, "RUNS_ROOT", tmp_path)
    monkeypatch.setattr(routes, "_ragas_runtime_available", lambda: False)
    monkeypatch.setattr(
        routes,
        "_load_recent_live_logs",
        AsyncMock(
            return_value=[
                {
                    "trace_id": "trace-1",
                    "timestamp_text": "23/12/2026 14:00 UTC",
                    "user_query": "Thử việc?",
                    "observed_provider": "vertex",
                    "observed_model": "gemini",
                    "context_count": 2,
                    "faithfulness": None,
                    "answer_relevance": None,
                    "ragas_status": "pending",
                }
            ]
        ),
    )

    app = FastAPI()
    app.dependency_overrides[require_admin] = lambda: {"_id": "adm", "role": "admin"}
    app.include_router(routes.router)

    resp = TestClient(app).get("/admin/evaluations?run=run-1")
    assert resp.status_code == 200
    assert "data-eval-score-trace" not in resp.text
    assert "Chỉ khả dụng bản đầy đủ" in resp.text


def test_f4_workspaces_shows_login_prompt_for_guest_and_passes_workspace_user(monkeypatch):
    from app.api import workspace_routes
    from app.api.dependencies import optional_user

    monkeypatch.setattr(workspace_routes, "list_workspaces", AsyncMock(return_value=[]))

    app = FastAPI()
    app.state.reviewer_demo_mode = True
    app.state.demo_ai_daily_limit = 20
    app.include_router(workspace_routes.router)

    # Guest visitor sees inline login prompt inside create form
    app.dependency_overrides[optional_user] = lambda: None
    guest_resp = TestClient(app).get("/workspaces")
    assert guest_resp.status_code == 200
    assert 'data-demo-notice="guest"' in guest_resp.text
    assert 'href="/login">đăng nhập</a>' in guest_resp.text

    # Signed-in user sees signed-in notice and no guest login prompt inside form
    app.dependency_overrides[optional_user] = lambda: {"_id": "u1", "email": "qa@example.com", "role": "user"}
    user_resp = TestClient(app).get("/workspaces")
    assert user_resp.status_code == 200
    assert 'data-demo-notice="signed-in"' in user_resp.text
    assert 'href="/login">đăng nhập</a>' not in user_resp.text


def test_f7_account_form_omits_self_link_on_login_mode():
    login_html = _render_template("account_form.html", mode="login", form_enabled=True, csrf_token="tok")
    assert "Về đăng nhập" not in login_html

    for mode in ("register", "forgot", "reset", "verify_email"):
        html = _render_template("account_form.html", mode=mode, form_enabled=True, csrf_token="tok", token="abc")
        assert "Về đăng nhập" in html


def test_f7_legal_status_uses_vietnamese_terms_without_stray_english():
    req = SimpleNamespace(
        url=SimpleNamespace(path="/legal-status"),
        app=SimpleNamespace(state=SimpleNamespace(reviewer_demo_mode=False, demo_ai_daily_limit=20)),
    )
    html = _render_template(
        "legal_status.html",
        request=req,
        document_number="45/2019/QH14",
        as_of="2026-12-23",
        status_labels={"unknown": "Chưa rõ"},
        result={"status": "unknown", "document_number": "45/2019/QH14", "as_of": "2026-12-23", "events": []},
        corpus_matches=[],
        error="",
    )
    assert "quản trị viên" in html
    assert "Sổ hiệu lực" in html
    assert "sổ hiệu lực" in html
    assert "Registry chưa bao phủ" not in html
    assert "admin duyệt" not in html
    assert "trong registry" not in html
    assert "reviewer admin" not in html
