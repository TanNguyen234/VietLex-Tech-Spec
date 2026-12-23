from __future__ import annotations

import hashlib
import json
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock

import httpx
from fastapi import FastAPI
from fastapi.testclient import TestClient
from jinja2 import Environment, FileSystemLoader

APP_ROOT = Path(__file__).resolve().parents[2] / "app"


def _render_template(name: str, **ctx):
    env = Environment(loader=FileSystemLoader(APP_ROOT / "templates"), autoescape=True)
    return env.get_template(name).render(**ctx)


def test_fix1_session_rename_accepts_vietnamese_form_title_and_legacy_header(monkeypatch):
    from app.api import routes
    from app.api.dependencies import optional_user, verify_csrf

    rename_mock = AsyncMock(return_value=True)
    monkeypatch.setattr(routes, "rename_session", rename_mock)
    monkeypatch.setattr(routes, "get_sessions", AsyncMock(return_value=[]))

    app = FastAPI()
    app.dependency_overrides[verify_csrf] = lambda: "ok"
    app.dependency_overrides[optional_user] = lambda: {"_id": "u1", "email": "a@example.com"}
    app.include_router(routes.router)
    client = TestClient(app)

    # UTF-8 Vietnamese title in form field (works cleanly in browsers/Fetch/httpx)
    resp = client.post(
        "/sessions/s-1/rename",
        data={"csrf_token": "ok", "title": "Thử việc & Tiền lương 2019"},
    )
    assert resp.status_code == 200
    assert rename_mock.await_args_list[0].args[1] == "Thử việc & Tiền lương 2019"

    # Legacy ASCII HX-Prompt header remains supported
    resp2 = client.post(
        "/sessions/s-2/rename",
        data={"csrf_token": "ok"},
        headers={"HX-Prompt": "Ascii Title"},
    )
    assert resp2.status_code == 200
    assert rename_mock.await_args_list[1].args[1] == "Ascii Title"

    js = (APP_ROOT / "static" / "js" / "vietlex.js").read_text(encoding="utf-8")
    assert "headers:{'HX-Prompt':name}" not in js
    assert "title:name" in js


def test_fix2_online_exact_ref_ranks_code_ahead_of_resolution():
    from app.ingestion.content_store import DocumentMetadata
    from app.services.legal_browser import LegalBrowser, SupabaseLegalStore

    class FakeSupabase(SupabaseLegalStore):
        def __init__(self):
            self._meta = {
                281082: DocumentMetadata(
                    document_id=281082,
                    document_number="91/2015/QH13",
                    title="Nghị quyết 91/2015/QH13 về chương trình hoạt động giám sát",
                    source_url="https://example.org/nq",
                    legal_type="Nghị quyết",
                    legal_sectors="",
                    issuing_authority="Quốc hội",
                    issuance_date="2015-06-24",
                ),
                296215: DocumentMetadata(
                    document_id=296215,
                    document_number="91/2015/QH13",
                    title="Bộ luật dân sự 2015",
                    source_url="https://example.org/blds",
                    legal_type="Bộ luật",
                    legal_sectors="",
                    issuing_authority="Quốc hội",
                    issuance_date="2015-11-24",
                ),
            }

        def search(self, query: str, *, limit: int, filters=None, offset: int = 0) -> list[int]:
            return [281082, 296215]

        def get_metadata_many(self, ids: list[int]):
            return {i: self._meta[i] for i in ids if i in self._meta}

    fake = FakeSupabase()
    browser = LegalBrowser(store=fake, index=fake)
    results = browser.search("91/2015/QH13", limit=5)
    assert [r.document_id for r in results] == [296215, 281082]


def test_fix2_qdrant_body_search_defaults_to_newest_first_and_keeps_oldest_asc():
    from app.services.qdrant_full_doc_body_search import QdrantFullDocBodySearch

    content = "Điều 1. Thử việc\nThời gian thử việc là 60 ngày."
    digest = hashlib.sha256(content.encode()).hexdigest()
    captured: list[dict] = []

    def respond(request: httpx.Request):
        if request.method == "GET":
            return httpx.Response(200, json={"result": {
                "status": "green", "points_count": 1,
                "payload_schema": {"body": {"points": 1, "params": {
                    "type": "text", "phrase_matching": True, "ascii_folding": True,
                }}},
            }})
        captured.append(json.loads(request.read().decode()))
        return httpx.Response(200, json={"result": {"points": [{
            "id": 7, "payload": {"document_id": 7, "content_sha256": digest},
        }], "next_page_offset": None}})

    meta = SimpleNamespace(
        document_id=7, document_number="45/2019/QH14", title="Bộ luật Lao động 2019",
        source_url="https://example.org", legal_type="Bộ luật",
        issuing_authority="Quốc hội", issuance_date="2019-11-20",
    )
    store = SimpleNamespace(count_documents=lambda: 1, get_many=lambda ids: {
        7: SimpleNamespace(metadata=meta, content=content, content_sha256=digest),
    })
    index = QdrantFullDocBodySearch(
        url="https://qdrant.example", api_key="test",
        collection="legal-body-test", store=store,
        client=httpx.Client(transport=httpx.MockTransport(respond)),
    )

    index.search("thử việc", filters=None, limit=5, offset=0)
    assert captured[-1]["order_by"] == {"key": "issuance_date", "direction": "desc"}

    index.search("thử việc", filters=SimpleNamespace(sort="oldest"), limit=5, offset=0)
    assert captured[-1]["order_by"] == {"key": "issuance_date", "direction": "asc"}


def test_fix3_followup_detects_thoi_gian_do_and_thoi_han_do():
    from app.services.conversation_context import followup_context, is_explicit_followup

    q1 = "Thời gian thử việc tối đa đối với công việc cần trình độ đại học theo Bộ luật Lao động 2019 là bao lâu?"
    q2 = "Nếu hết thời gian đó mà doanh nghiệp vẫn tiếp tục trả 85% lương thì có đúng luật không?"
    q3 = "Trong thời hạn đó có được hủy hợp đồng không?"

    assert is_explicit_followup(q1) is False
    assert is_explicit_followup(q2) is True
    assert is_explicit_followup(q3) is True
    assert followup_context(q2, [{"user_query": q1}]) == q1


def test_fix4_search_and_reader_form_css_spacing_and_vietnamese_copy():
    css = (APP_ROOT / "static" / "css" / "vietlex-redesign.css").read_text(encoding="utf-8")
    assert ".legal-search-page form label{" in css
    assert ".legal-search-page form select,.legal-search-page form input[type=date]{" in css
    assert "max-width:100%" in css
    assert ".document-main form label{" in css

    html = (APP_ROOT / "templates" / "legal_search.html").read_text(encoding="utf-8")
    assert "Sổ hiệu lực chưa có lịch sử đầy đủ" in html
    assert "Registry chưa có lịch sử đầy đủ" not in html


def test_fix5_evaluation_lab_renders_vietnamese_labels_for_run_kind_status_and_metrics():
    req = SimpleNamespace(
        url=SimpleNamespace(path="/evaluation-lab"),
        app=SimpleNamespace(state=SimpleNamespace(reviewer_demo_mode=False, demo_ai_daily_limit=20)),
    )
    lab = {
        "status": "available",
        "run_kind": "answer",
        "record_count": 50,
        "displayed_count": 50,
        "truncated": False,
        "status_counts": {"ok": 50},
        "quality_gate": None,
        "boundary": "bounded",
        "provenance": {"run_id": "run-test", "provenance_status": "ok"},
        "deterministic_metrics": {
            "token_f1": {
                "mean": 0.25,
                "coverage": 50,
                "total": 50,
                "skipped": 0,
                "numerator": 12.5,
                "denominator": 50,
                "skip_reasons": {},
            }
        },
        "ragas_metrics": {},
        "cases": [],
        "case": None,
    }
    html = _render_template(
        "evaluation_lab.html",
        request=req,
        admin_view=False,
        lab=lab,
        runs=["run-test"],
        selected_run="run-test",
        selected_case_id="",
    )
    assert "Đánh giá trả lời" in html
    assert "Hợp lệ" in html
    assert "0.2500" in html
    assert "Độ khớp từ (F1)" in html


def test_fix6_report_body_fills_empty_sections_with_explicit_note():
    from app.services.report_deliverables import report_body

    analysis = {
        "result": {
            "report": {
                "issue": "Kiểm tra thử việc",
                "analysis": [{"text": "Tối đa 60 ngày", "evidence_ids": ["e-1"]}],
                "exceptions": [],
                "checklist": [],
                "unknown": [],
            }
        }
    }
    body = report_body(analysis)
    assert "- Tối đa 60 ngày [e-1]" in body
    assert "## 3. Ngoại lệ và điều kiện áp dụng\n- Chưa ghi nhận nội dung trong các nguồn đã chọn." in body
    assert "## 4. Danh mục rà soát thực thi\n- Chưa ghi nhận nội dung trong các nguồn đã chọn." in body
