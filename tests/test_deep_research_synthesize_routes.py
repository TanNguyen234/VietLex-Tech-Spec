from __future__ import annotations

from unittest.mock import AsyncMock

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.api.dependencies import optional_user, verify_csrf


@pytest.fixture
def client():
    from app.api.research_report_routes import router

    app = FastAPI()

    @app.middleware("http")
    async def identity(request, call_next):
        request.state.client_id = "owner-a"
        return await call_next(request)

    app.dependency_overrides[verify_csrf] = lambda: "valid"
    app.dependency_overrides[optional_user] = lambda: None
    app.include_router(router)
    return TestClient(app)


def test_synthesize_route_autopins_discovered_sources_and_returns_preview_and_exports(
    client, monkeypatch
) -> None:
    pinned_store: list[dict] = []
    source_record = {
        "url": "https://congbao.chinhphu.vn/nd-168-2024.htm",
        "title": "Nghị định 168/2024/NĐ-CP",
        "document_number": "168/2024/NĐ-CP",
        "issued_date": "2024-12-26",
        "sha256": "abc" * 20,
        "retrieved_at": "2026-11-24T07:00:00+00:00",
        "text": "Điều 7. Phạt tiền người điều khiển xe mô tô không chấp hành tín hiệu đèn giao thông.",
        "pages": [{"page": 1, "text": "Điều 7. Phạt tiền người điều khiển xe mô tô không chấp hành tín hiệu đèn giao thông."}],
        "page_start": 1,
        "page_end": 1,
        "snapshot_key": "snap-1",
        "snapshot_scope_sha256": "scope-1",
    }
    workspace = {
        "workspace_id": "w-1",
        "title": "Giao thông",
        "evidence": pinned_store,
        "analyses": [
            {
                "analysis_id": "run-123",
                "kind": "trusted_sources",
                "research_mode": "free_web_research",
                "result": {"sources": [source_record]},
            }
        ],
    }

    async def fake_pin(workspace_id, evidence, client_id, user_id=None):
        if any(item["evidence_id"] == evidence["evidence_id"] for item in pinned_store):
            return False
        pinned_store.append(evidence)
        return True

    synth_mock = AsyncMock(
        return_value={
            "status": "ok",
            "markdown": "## Tóm tắt\nPhạt tiền người điều khiển xe mô tô [1].\n\n| Hành vi | Căn cứ |\n| --- | --- |\n| Vượt đèn đỏ | Điều 7 [1] |",
            "sources": [],
            "cited_indices": [1],
            "provider": "gemini",
            "model": "gemini-2.5-flash",
            "provider_status": "success",
        }
    )
    save_mock = AsyncMock(return_value=True)

    monkeypatch.setattr("app.api.workspace_routes.get_workspace", AsyncMock(return_value=workspace))
    monkeypatch.setattr("app.api.research_report_routes.pin_workspace_evidence", fake_pin)
    monkeypatch.setattr("app.api.research_report_routes.synthesize_deep_research_report", synth_mock)
    monkeypatch.setattr("app.api.research_report_routes.save_workspace_analysis", save_mock)
    monkeypatch.setattr("app.api.research_report_routes.log_interaction", AsyncMock(return_value={"trace_id": "t"}))
    monkeypatch.setattr(
        "app.api.trusted_source_routes._resolve_trusted_source",
        lambda *_args, **_kwargs: source_record,
    )

    resp = client.post(
        "/workspaces/w-1/research/synthesize",
        data={
            "csrf_token": "valid",
            "question": "Các hành vi vi phạm đường bộ phổ biến",
            "analysis_id": "run-123",
        },
    )

    assert resp.status_code == 200
    body = resp.json()
    assert body["status"] == "ok"
    assert len(pinned_store) == 1
    assert body["evidence_ids"] == [pinned_store[0]["evidence_id"]]
    assert '<table class="report-table">' in body["preview_html"]
    assert f'href="#report-source-{pinned_store[0]["evidence_id"]}"' in body["preview_html"]
    assert body["export_docx_url"].endswith("?format=docx")
    assert body["export_md_url"].endswith("?format=md")
    assert "/workspaces/w-1/reports/" in body["editor_url"]
    saved = save_mock.await_args.args[1]
    assert saved["kind"] == "research_report"
    assert saved["deep_research_synthesis"] is True
    assert saved["markdown"] == body["markdown"]


def test_synthesize_route_followup_uses_existing_evidence_and_enforces_ownership_and_422(
    client, monkeypatch
) -> None:
    workspace = {
        "workspace_id": "w-1",
        "evidence": [
            {
                "evidence_id": "ev-1",
                "citation": "Nghị định 168/2024/NĐ-CP",
                "excerpt": "Điều 7 quy định mức phạt với xe mô tô.",
                "original": "Điều 7 quy định mức phạt với xe mô tô.",
                "source_url": "https://congbao.chinhphu.vn/168.htm",
            }
        ],
        "analyses": [],
    }
    synth_mock = AsyncMock(
        return_value={
            "status": "ok",
            "markdown": "## Giải đáp tiếp\nXe mô tô áp dụng Điều 7 [1].",
            "sources": [],
            "cited_indices": [1],
            "provider": "gemini",
            "model": "gemini-2.5-flash",
            "provider_status": "success",
        }
    )
    monkeypatch.setattr("app.api.workspace_routes.get_workspace", AsyncMock(return_value=workspace))
    monkeypatch.setattr("app.api.research_report_routes.synthesize_deep_research_report", synth_mock)
    monkeypatch.setattr("app.api.research_report_routes.save_workspace_analysis", AsyncMock(return_value=True))
    monkeypatch.setattr("app.api.research_report_routes.log_interaction", AsyncMock(return_value={"trace_id": "t"}))

    resp = client.post(
        "/workspaces/w-1/research/synthesize",
        data={
            "csrf_token": "valid",
            "question": "Vi phạm đường bộ",
            "evidence_ids": "ev-1",
            "follow_up": "Xe máy phạt bao nhiêu?",
        },
    )
    assert resp.status_code == 200
    assert synth_mock.await_args.kwargs["follow_up"] == "Xe máy phạt bao nhiêu?"

    empty_ws = {"workspace_id": "w-1", "evidence": [], "analyses": []}
    monkeypatch.setattr("app.api.workspace_routes.get_workspace", AsyncMock(return_value=empty_ws))
    no_ev = client.post(
        "/workspaces/w-1/research/synthesize",
        data={"csrf_token": "valid", "question": "Vi phạm đường bộ"},
    )
    assert no_ev.status_code == 422
    assert no_ev.json()["detail"] == "insufficient_evidence"

    monkeypatch.setattr("app.api.workspace_routes.get_workspace", AsyncMock(return_value=None))
    not_owned = client.post(
        "/workspaces/w-missing/research/synthesize",
        data={"csrf_token": "valid", "question": "Vi phạm đường bộ"},
    )
    assert not_owned.status_code == 404
