from __future__ import annotations

from html.parser import HTMLParser
from types import SimpleNamespace

from fastapi import FastAPI
from fastapi.testclient import TestClient
from jinja2 import Environment, FileSystemLoader, select_autoescape
from starlette.requests import Request

from app.api import legal_routes, product_quality_routes
from app.api.dependencies import require_admin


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


def test_admin_corpus_renders_health_kpis_and_fallback_when_summary_missing(monkeypatch) -> None:
    app = FastAPI()
    app.include_router(product_quality_routes.router)
    app.dependency_overrides[require_admin] = lambda: {"_id": "admin-1", "role": "admin"}
    monkeypatch.setattr(product_quality_routes.limiter, "enabled", False)

    rows = [
        {
            "document_id": 101,
            "document_number": "45/2019/QH14",
            "title": "Bộ luật Lao động 2019",
            "legal_type": "Bộ luật",
            "issuance_date": None,
            "source_url": "https://vbpl.vn/doc/101",
        }
    ]

    # Case 1: browser exposes corpus_health_summary()
    monkeypatch.setattr(
        legal_routes,
        "browser",
        SimpleNamespace(
            quality_queue=lambda issue, offset=0: rows,
            corpus_health_summary=lambda: {
                "total_documents": 518255,
                "missing_date_count": 1240,
                "missing_source_count": 320,
                "backend": "SQLite local",
            },
        ),
    )
    client = TestClient(app)
    resp = client.get("/admin/corpus?issue=missing_date")
    assert resp.status_code == 200
    assert "admin-kpis" in resp.text
    assert "518,255" in resp.text or "518255" in resp.text
    assert "1,240" in resp.text or "1240" in resp.text
    assert "Kiểm toán" in resp.text or "Mục đích trang này" in resp.text
    assert "Mở văn bản" in resp.text
    _assert_csp_clean(resp.text)

    # Case 2: legacy mock without corpus_health_summary still renders cleanly
    monkeypatch.setattr(
        legal_routes,
        "browser",
        SimpleNamespace(quality_queue=lambda issue, offset=0: rows),
    )
    fallback_resp = client.get("/admin/corpus")
    assert fallback_resp.status_code == 200
    assert "45/2019/QH14" in fallback_resp.text
    _assert_csp_clean(fallback_resp.text)


def test_workspaces_renders_simplified_three_step_stepper_and_preserves_hooks() -> None:
    env = Environment(loader=FileSystemLoader("app/templates"), autoescape=select_autoescape())
    app = FastAPI()
    app.state.free_web_research_enabled = True
    request = Request(
        {
            "type": "http",
            "path": "/workspaces/ws-1",
            "headers": [],
            "query_string": b"",
            "app": app,
        }
    )
    workspace = {
        "workspace_id": "ws-1",
        "title": "Hồ sơ thực tập & thử việc",
        "status": "active",
        "evidence": [
            {
                "evidence_id": "ev-1",
                "citation": "15/2019/NĐ-CP · Điều 43",
                "title": "Nghị định 15/2019/NĐ-CP",
                "excerpt": "Khoản 5 Điều 43 quy định trả tiền lương cho học sinh, sinh viên trực tiếp tham gia lao động.",
                "document_id": 202,
            }
        ],
        "documents": [],
        "analyses": [],
        "research_runs": [],
    }
    html = env.get_template("research_workspace.html").render(
        request=request,
        workspace=workspace,
        csrf_token="c" * 64,
        selected_ids=[],
        models=[{"id": "legal-core-model", "label": "Legal Core"}],
        user={"role": "admin", "email": "admin@vietlex.local"},
        official_research_enabled=True,
        analysis_tools_enabled=True,
    )
    assert "Bước 1" in html
    assert "Bước 2" in html
    assert "Bước 3" in html
    assert "data-tool-picker" in html
    assert "data-select-all-evidence" in html
    assert 'id="sources"' in html
    assert 'id="analysis"' in html
    assert 'id="reports"' in html
    assert 'id="activity"' in html
    assert "data-cancel-free-research" in html
    assert "'research_mode':analysis.research_mode|default(none)" in (
        Path_html := open("app/templates/research_workspace.html", encoding="utf-8").read()
    )
    assert len(Path_html) > 0
    _assert_csp_clean(html)


def test_workspace_step_number_uses_vietnamese_display_font() -> None:
    css = open("app/static/css/research-workflow.css", encoding="utf-8").read()
    step_rule = next(
        line for line in css.splitlines() if ".step-number{" in line
    )
    assert "var(--display-font" in step_rule
    assert not step_rule.startswith(".step-number{font-family:Georgia")
