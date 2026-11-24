from unittest.mock import AsyncMock

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.api.dependencies import optional_user, verify_csrf, verify_csrf_header
from app.services.research_analysis import (
    ComparisonFinding,
    ComparisonResult,
    ObligationMatrixResult,
    ObligationRow,
)


@pytest.fixture
def client():
    from app.api.workspace_routes import router

    app = FastAPI()

    @app.middleware("http")
    async def identity(request, call_next):
        request.state.client_id = "owner-a"
        return await call_next(request)

    app.dependency_overrides[verify_csrf] = lambda: "valid"
    app.dependency_overrides[verify_csrf_header] = lambda: "valid"
    app.dependency_overrides[optional_user] = lambda: None
    app.include_router(router)
    return TestClient(app)


def test_create_workspace_uses_request_owner(client, monkeypatch) -> None:
    create = AsyncMock(return_value={"workspace_id": "w-1"})
    monkeypatch.setattr("app.api.workspace_routes.create_workspace", create)
    monkeypatch.setattr("app.api.workspace_routes.uuid.uuid4", lambda: "w-1")

    response = client.post(
        "/workspaces",
        data={"title": "Hồ sơ lao động", "description": "Thử việc"},
        follow_redirects=False,
    )

    assert response.status_code == 303
    assert response.headers["location"] == "/workspaces/w-1"
    create.assert_awaited_once_with(
        "w-1", "Hồ sơ lao động", "Thử việc", "owner-a", user_id=None
    )


def test_workspace_detail_is_owner_scoped(client, monkeypatch) -> None:
    get = AsyncMock(return_value=None)
    monkeypatch.setattr("app.api.workspace_routes.get_workspace", get)

    response = client.get("/workspaces/not-owned")

    assert response.status_code == 404
    get.assert_awaited_once_with("not-owned", "owner-a", user_id=None)


def test_workspace_list_and_detail_render_empty_states(client, monkeypatch) -> None:
    workspace = {
        "workspace_id": "w-1",
        "title": "Hồ sơ lao động",
        "description": "Thử việc",
        "evidence": [],
        "analyses": [],
    }
    monkeypatch.setattr(
        "app.api.workspace_routes.list_workspaces", AsyncMock(return_value=[])
    )
    monkeypatch.setattr(
        "app.api.workspace_routes.get_workspace", AsyncMock(return_value=workspace)
    )

    listing = client.get("/workspaces")
    detail = client.get("/workspaces/w-1")

    assert listing.status_code == 200
    assert listing.cookies.get("csrf_token")
    assert listing.cookies["csrf_token"] in listing.text
    assert "Chưa có hồ sơ" in listing.text
    assert detail.status_code == 200
    assert "Chưa có bằng chứng được ghim" in detail.text
    assert "Tra cứu nguồn pháp luật chính thức" in detail.text


def test_workspace_options_use_authenticated_owner_and_return_bounded_projection(
    client, monkeypatch
) -> None:
    client.app.dependency_overrides[optional_user] = lambda: {"_id": "user-1"}
    workspaces = [
        {
            "workspace_id": f"w-{index}",
            "title": "x" * 130,
            "description": "private content",
            "evidence": [{"excerpt": "private evidence"}],
        }
        for index in range(101)
    ]
    list_owned = AsyncMock(return_value=workspaces)
    monkeypatch.setattr("app.api.workspace_routes.list_workspaces", list_owned)

    response = client.get("/api/workspaces")

    assert response.status_code == 200
    list_owned.assert_awaited_once_with("owner-a", user_id="user-1")
    result = response.json()["workspaces"]
    assert len(result) == 100
    assert result[0] == {"workspace_id": "w-0", "title": "x" * 120}


def test_workspace_hides_official_research_when_feature_is_disabled(
    client, monkeypatch
) -> None:
    monkeypatch.setattr(
        "app.api.workspace_routes.get_workspace",
        AsyncMock(return_value={"workspace_id": "w-1", "evidence": [], "analyses": []}),
    )
    monkeypatch.setattr(
        "app.api.workspace_routes.settings.OFFICIAL_WEB_RESEARCH_ENABLED", False
    )

    response = client.get("/workspaces/w-1")

    assert response.status_code == 200
    assert "Tra cứu nguồn pháp luật chính thức" not in response.text


def test_pin_evidence_resolves_owned_trace_and_index(client, monkeypatch) -> None:
    monkeypatch.setattr(
        "app.api.workspace_routes.get_workspace",
        AsyncMock(return_value={"workspace_id": "w-1", "evidence": []}),
    )
    monkeypatch.setattr(
        "app.api.workspace_routes.get_owned_interaction",
        AsyncMock(
            return_value={
                "trace_id": "trace-1",
                "bot_response": "Theo Điều 25...",
                "contexts": [
                    "[45/2019/QH14, Điều 25]\nID tài liệu: 123\nTrích đoạn gốc"
                ],
            }
        ),
    )
    pin = AsyncMock(return_value=True)
    monkeypatch.setattr("app.api.workspace_routes.pin_workspace_evidence", pin)

    response = client.post(
        "/workspaces/w-1/evidence",
        data={"trace_id": "trace-1", "evidence_index": "0", "note": "Quan trọng"},
    )

    assert response.status_code == 200
    evidence = pin.await_args.args[1]
    assert evidence["original"].endswith("Trích đoạn gốc")
    assert evidence["document_id"] == 123
    assert evidence["note"] == "Quan trọng"
    assert evidence["introduced_by_claim"] == "Theo Điều 25..."


@pytest.mark.parametrize("ephemeral", [False, True])
def test_pin_restores_trusted_context_from_mongo_provenance(client, monkeypatch, ephemeral) -> None:
    from types import SimpleNamespace

    import app.database as database
    from app.services.evidence_presenter import (
        TrustedOfficialEvidenceContext,
        EphemeralOfficialEvidenceContext,
        evidence_context_provenance,
    )

    context_type = EphemeralOfficialEvidenceContext if ephemeral else TrustedOfficialEvidenceContext
    trusted = context_type(
        "[Nguồn chính thức ngoài VietLex · 45/2019/QH14]\n"
        "Nguồn: https://vanban.chinhphu.vn/default.aspx?docid=123\n"
        "Nguồn loại: official_external\n"
        "Hiệu lực pháp lý: unverified\n"
        f"SHA-256 nguồn: {'b' * 64}\n"
        "Thời điểm đọc: 2026-10-15T10:00:00+00:00\n"
        "Phương thức đọc: visible_html_text\n"
        "Tiêu đề: Bộ luật Lao động\n"
        "Mức lương thử việc ít nhất bằng 85%."
    )
    plain_lookalike = str(trusted)
    row = {
        "_id": "trace-official-context",
        "trace_id": "trace-official-context",
        "client_id": "owner-a",
        "bot_response": "Theo nguồn chính thức...",
        # Mongo/BSON returns these as strings plus a plain metadata sidecar.
        "contexts": [str(trusted), plain_lookalike],
        "context_provenance": [evidence_context_provenance(trusted), None],
    }
    logs = SimpleNamespace(
        find_one=AsyncMock(side_effect=[dict(row), dict(row)])
    )
    monkeypatch.setattr(database.settings, "APP_ENV", "production")
    monkeypatch.setattr(
        database, "get_db", lambda: SimpleNamespace(evaluation_logs=logs)
    )
    monkeypatch.setattr(
        "app.api.workspace_routes.get_owned_interaction", database.get_owned_interaction
    )
    monkeypatch.setattr(
        "app.api.workspace_routes.get_workspace",
        AsyncMock(return_value={"workspace_id": "w-1", "evidence": []}),
    )
    pin = AsyncMock(return_value=True)
    monkeypatch.setattr("app.api.workspace_routes.pin_workspace_evidence", pin)

    trusted_response = client.post(
        "/workspaces/w-1/evidence",
        data={"trace_id": "trace-official-context", "evidence_index": "0"},
    )
    plain_response = client.post(
        "/workspaces/w-1/evidence",
        data={"trace_id": "trace-official-context", "evidence_index": "1"},
    )

    assert trusted_response.status_code == 200
    trusted_evidence = pin.await_args_list[0].args[1]
    assert trusted_evidence["source_type"] == "official_external"
    assert trusted_evidence["legal_effect_status"] == "unverified"
    assert trusted_evidence["source_sha256"] == "b" * 64
    assert trusted_evidence["retrieved_at"] == "2026-10-15T10:00:00+00:00"
    assert trusted_evidence["read_method"] == "visible_html_text"

    assert plain_response.status_code == 200
    plain_evidence = pin.await_args_list[1].args[1]
    assert plain_evidence["source_type"] is None
    assert plain_evidence["legal_effect_status"] is None
    assert plain_evidence["source_sha256"] is None


def test_pin_rejects_invalid_evidence_index(client, monkeypatch) -> None:
    monkeypatch.setattr(
        "app.api.workspace_routes.get_workspace",
        AsyncMock(return_value={"workspace_id": "w-1", "evidence": []}),
    )
    monkeypatch.setattr(
        "app.api.workspace_routes.get_owned_interaction",
        AsyncMock(return_value={"contexts": ["one"]}),
    )

    response = client.post(
        "/workspaces/w-1/evidence",
        data={"trace_id": "trace-1", "evidence_index": "4"},
    )

    assert response.status_code == 422


def test_selected_analysis_fails_without_selected_workspace_evidence(
    client, monkeypatch
) -> None:
    monkeypatch.setattr(
        "app.api.workspace_routes.get_workspace",
        AsyncMock(return_value={"workspace_id": "w-1", "evidence": []}),
    )
    generate = AsyncMock()
    monkeypatch.setattr(
        "app.api.workspace_routes.generate_selected_evidence_answer", generate
    )

    response = client.post(
        "/workspaces/w-1/analyses/selected",
        data={"question": "Phân tích", "evidence_ids": "missing"},
    )

    assert response.status_code == 422
    assert response.json()["detail"] == "insufficient_evidence"
    generate.assert_not_awaited()


def test_selected_analysis_passes_only_server_resolved_evidence(
    client, monkeypatch
) -> None:
    selected = {"evidence_id": "ev-1", "original": "Điều 1", "citation": "Điều 1"}
    monkeypatch.setattr(
        "app.api.workspace_routes.get_workspace",
        AsyncMock(return_value={"workspace_id": "w-1", "evidence": [selected]}),
    )
    generate = AsyncMock(
        return_value={
            "status": "ok",
            "text": "Kết quả",
            "provider": "test",
            "model": "test-model",
        }
    )
    monkeypatch.setattr(
        "app.api.workspace_routes.generate_selected_evidence_answer", generate
    )
    monkeypatch.setattr(
        "app.api.workspace_routes.save_workspace_analysis", AsyncMock(return_value=True)
    )

    response = client.post(
        "/workspaces/w-1/analyses/selected",
        data={"question": "Phân tích", "evidence_ids": "ev-1"},
    )

    assert response.status_code == 200
    assert response.json()["evidence_scope"] == 1
    assert generate.await_args.args[1] == [selected]

    rejected = client.post(
        "/workspaces/w-1/analyses/selected",
        data={"question": "Phân tích", "evidence_ids": "ev-1,forged"},
    )
    assert rejected.status_code == 422
    assert generate.await_count == 1


def test_compare_persists_validated_evidence_links(client, monkeypatch) -> None:
    evidence = [
        {"evidence_id": "ev-a", "original": "A"},
        {"evidence_id": "ev-b", "original": "B"},
    ]
    monkeypatch.setattr(
        "app.api.workspace_routes.get_workspace",
        AsyncMock(return_value={"workspace_id": "w-1", "evidence": evidence}),
    )
    generated = ComparisonResult(
        findings=[
            ComparisonFinding(
                topic="Thời hạn",
                document_a_finding="30 ngày",
                document_b_finding="45 ngày",
                interpretation="Khác nhau",
                evidence_a=["ev-a"],
                evidence_b=["ev-b"],
                support_state="directly_supported",
                change_type="difference",
            )
        ]
    )
    monkeypatch.setattr(
        "app.api.workspace_routes.generate_comparison",
        AsyncMock(return_value=(generated, {"provider": "test", "model": "model"})),
    )
    save = AsyncMock(return_value=True)
    monkeypatch.setattr("app.api.workspace_routes.save_workspace_analysis", save)
    response = client.post(
        "/workspaces/w-1/analyses/compare",
        data={"evidence_a": "ev-a", "evidence_b": "ev-b"},
    )

    assert response.status_code == 200
    assert response.json()["result"]["findings"][0]["evidence_a"] == ["ev-a"]
    assert save.await_args.args[1]["status"] == "ok"
    assert save.await_args.args[1]["evidence_snapshot"][0]["original"] == "A"


def test_workspace_mutations_enforce_csrf_and_authenticated_owner(
    client, monkeypatch
) -> None:
    client.app.dependency_overrides.pop(verify_csrf)
    client.app.dependency_overrides.pop(verify_csrf_header)
    assert (
        client.post(
            "/workspaces", data={"title": "X", "csrf_token": "forged"}
        ).status_code
        == 403
    )
    assert client.delete("/workspaces/w-1").status_code == 403
    client.app.dependency_overrides[verify_csrf] = lambda: "valid"
    client.app.dependency_overrides[verify_csrf_header] = lambda: "valid"
    client.app.dependency_overrides[optional_user] = lambda: {"_id": "user-1"}
    owned = AsyncMock(return_value={"workspace_id": "w-1", "evidence": []})
    update = AsyncMock(return_value=True)
    delete = AsyncMock(return_value=True)
    monkeypatch.setattr("app.api.workspace_routes.get_workspace", owned)
    monkeypatch.setattr("app.api.workspace_routes.update_workspace", update)
    monkeypatch.setattr("app.api.workspace_routes.delete_workspace", delete)
    assert (
        client.post(
            "/workspaces/w-1", data={"title": "Renamed"}, follow_redirects=False
        ).status_code
        == 303
    )
    assert client.delete("/workspaces/w-1").status_code == 200
    assert all(call.kwargs["user_id"] == "user-1" for call in owned.await_args_list)
    delete.assert_awaited_once_with("w-1", "owner-a", user_id="user-1")


def test_malformed_model_output_is_persisted_as_error(client, monkeypatch) -> None:
    from pydantic import ValidationError
    from app.services.research_analysis import parse_comparison

    try:
        parse_comparison("invalid-json", {"ev-a", "ev-b"})
    except ValidationError as error:
        invalid = error
    monkeypatch.setattr(
        "app.api.workspace_routes.get_workspace",
        AsyncMock(
            return_value={
                "evidence": [{"evidence_id": "ev-a"}, {"evidence_id": "ev-b"}]
            }
        ),
    )
    monkeypatch.setattr(
        "app.api.workspace_routes.generate_comparison", AsyncMock(side_effect=invalid)
    )
    saved = AsyncMock(return_value=True)
    monkeypatch.setattr("app.api.workspace_routes.save_workspace_analysis", saved)
    response = client.post(
        "/workspaces/w-1/analyses/compare",
        data={"evidence_a": "ev-a", "evidence_b": "ev-b"},
    )
    assert response.status_code == 502
    assert response.json()["status"] == "invalid_structured_response"
    assert "invalid-json" not in response.text


def test_saved_analysis_renders_with_datetimes_and_escaped_sources(
    client, monkeypatch
) -> None:
    from datetime import datetime, timezone

    workspace = {
        "workspace_id": "w-1",
        "title": "Research",
        "description": "",
        "evidence": [],
        "analyses": [
            {
                "kind": "comparison",
                "status": "ok",
                "created_at": datetime.now(timezone.utc),
                "result": {"findings": []},
            }
        ],
    }
    monkeypatch.setattr(
        "app.api.workspace_routes.get_workspace", AsyncMock(return_value=workspace)
    )
    response = client.get("/workspaces/w-1")
    assert response.status_code == 200
    assert "data-saved-analysis" in response.text


def test_obligation_matrix_returns_typed_degraded_state(client, monkeypatch) -> None:
    evidence = [{"evidence_id": "ev-1", "original": "Bên A phải báo cáo."}]
    monkeypatch.setattr(
        "app.api.workspace_routes.get_workspace",
        AsyncMock(return_value={"workspace_id": "w-1", "evidence": evidence}),
    )
    generated = ObligationMatrixResult(
        rows=[
            ObligationRow(
                subject="Bên A",
                action="Báo cáo",
                modality="required",
                evidence_ids=["ev-1"],
                support_state="needs_verification",
            )
        ]
    )
    monkeypatch.setattr(
        "app.api.workspace_routes.generate_obligation_matrix",
        AsyncMock(return_value=(generated, {"provider": "test", "model": "model"})),
    )
    monkeypatch.setattr(
        "app.api.workspace_routes.save_workspace_analysis", AsyncMock(return_value=True)
    )

    response = client.post(
        "/workspaces/w-1/analyses/obligations", data={"evidence_ids": "ev-1"}
    )

    assert response.status_code == 200
    assert response.json()["result"]["rows"][0]["modality"] == "required"


def test_deep_research_plan_is_previewed_without_provider_call(client, monkeypatch) -> None:
    monkeypatch.setattr(
        "app.api.workspace_routes.get_workspace",
        AsyncMock(return_value={"workspace_id": "w-1", "evidence": [], "analyses": []}),
    )

    response = client.post(
        "/workspaces/w-1/research/plan",
        data={"question": "Điều kiện chấm dứt hợp đồng lao động?"},
    )

    assert response.status_code == 200
    assert len(response.json()["steps"]) == 5
    assert response.json()["status"] == "draft"
    assert client.post(
        "/workspaces/w-1/research/plan", data={"question": "   "}
    ).status_code == 422


def test_keyword_planning_is_explicit_and_owner_scoped(client, monkeypatch):
    from app.services.deep_research import build_research_plan
    monkeypatch.setattr('app.api.workspace_routes.get_workspace',AsyncMock(return_value={'workspace_id':'w-1'}))
    prepare=AsyncMock(return_value=build_research_plan('Câu hỏi'))
    monkeypatch.setattr('app.api.workspace_routes.prepare_research_plan',prepare,raising=False)
    monkeypatch.setattr('app.api.workspace_routes.log_interaction',AsyncMock(return_value={}))
    response=client.post('/workspaces/w-1/research/plan',data={'question':'Câu hỏi','suggest_keywords':'true'})
    assert response.status_code==200
    prepare.assert_awaited_once_with('Câu hỏi')


def test_deep_research_run_persists_owner_scoped_result_and_provider_calls(
    client, monkeypatch
) -> None:
    from app.services.deep_research import DeepResearchResult, ResearchStepResult

    monkeypatch.setattr(
        "app.api.workspace_routes.get_workspace",
        AsyncMock(return_value={"workspace_id": "w-1", "evidence": [], "analyses": []}),
    )
    plan_response = client.post(
        "/workspaces/w-1/research/plan", data={"question": "Câu hỏi pháp lý"}
    )
    result = DeepResearchResult(
        status="partial",
        question="Câu hỏi pháp lý",
        plan_id=plan_response.json()["plan_id"],
        steps=[
            ResearchStepResult(
                step_id="legal_basis",
                title="Căn cứ pháp lý",
                query="Câu hỏi pháp lý căn cứ pháp lý",
                status="no_results",
            )
        ],
        provider="chinhphu_official_portal",
        model="webforms-search-v1",
    )
    monkeypatch.setattr(
        "app.api.workspace_routes.run_deep_research", AsyncMock(return_value=result)
    )
    save = AsyncMock(return_value=True)
    monkeypatch.setattr("app.api.workspace_routes.save_workspace_analysis", save)
    log = AsyncMock(return_value={})
    monkeypatch.setattr("app.api.workspace_routes.log_interaction", log)
    update_status = AsyncMock(return_value=True)
    monkeypatch.setattr(
        "app.api.workspace_routes.update_interaction_request_status", update_status
    )

    response = client.post(
        "/workspaces/w-1/research/run",
        data={"plan": plan_response.text},
    )

    assert response.status_code == 200
    saved = save.await_args.args[1]
    assert saved["kind"] == "deep_research"
    assert saved["status"] == "partial"
    assert save.await_args.kwargs["user_id"] is None
    assert saved["plan"]["plan_id"] == saved["result"]["plan_id"]
    assert saved["admin_trace_status"] == "unavailable"
    assert log.await_args.kwargs["request_metadata"]["path"].endswith("/research/run")

    save.return_value = False
    changed = client.post(
        "/workspaces/w-1/research/run",
        data={"plan": plan_response.text},
    )
    assert changed.status_code == 409
    failed_analysis_id = save.await_args.args[1]["analysis_id"]
    update_status.assert_awaited_once_with(failed_analysis_id, "workspace_changed")


@pytest.mark.parametrize('ocr_enabled', [False, True])
def test_workspace_upload_keeps_original_private_and_returns_only_metadata(
    client, monkeypatch, ocr_enabled
) -> None:
    from app.services.workspace_documents import (
        ExtractedWorkspaceDocument,
        WorkspaceClause,
    )

    monkeypatch.setattr(
        "app.api.workspace_routes.get_workspace",
        AsyncMock(return_value={"workspace_id": "w-1", "documents": []}),
    )
    extracted = ExtractedWorkspaceDocument(
        document_id="a" * 24,
        filename="contract.txt",
        file_type="txt",
        media_type="text/plain",
        sha256="a" * 64,
        size_bytes=20,
        extracted_characters=12,
        clauses=[
            WorkspaceClause(
                clause_id=f"{'a' * 24}-001",
                title="Điều 1",
                text="Nội dung thật",
                order=1,
            )
        ],
    )
    extract = pytest.importorskip("unittest.mock").Mock(return_value=extracted)
    save = AsyncMock(return_value=True)
    monkeypatch.setattr("app.api.workspace_routes.extract_workspace_document", extract)
    monkeypatch.setattr("app.api.workspace_routes.save_workspace_document", save)
    ocr = AsyncMock(return_value=extracted)
    monkeypatch.setattr('app.api.workspace_routes.extract_ocr_document', ocr, raising=False)
    monkeypatch.setattr('app.api.workspace_routes.log_interaction', AsyncMock())

    response = client.post(
        "/workspaces/w-1/documents",
        data={"csrf_token": "valid", "ocr_enabled": str(ocr_enabled).lower()},
        files={"document": ("contract.txt", b"raw file bytes", "text/plain")},
    )

    assert response.status_code == 200
    assert response.json()["document_id"] == "a" * 24
    persisted = save.await_args.args[1]
    assert persisted["clauses"][0]["text"] == "Nội dung thật"
    assert save.await_args.kwargs['original_bytes'] == b"raw file bytes"
    assert response.json()['original_available'] is True
    assert 'original_bytes' not in response.text
    if ocr_enabled:
        ocr.assert_awaited_once()
        extract.assert_not_called()
    else:
        ocr.assert_not_awaited()


def test_ocr_failure_is_typed_and_never_saves_incomplete_document(client, monkeypatch):
    from app.services.workspace_documents import DocumentExtractionError
    monkeypatch.setattr('app.api.workspace_routes.get_workspace', AsyncMock(return_value={'documents': []}))
    monkeypatch.setattr('app.api.workspace_routes.extract_ocr_document', AsyncMock(side_effect=DocumentExtractionError('ocr_incomplete')), raising=False)
    save = AsyncMock()
    logged = AsyncMock()
    monkeypatch.setattr('app.api.workspace_routes.save_workspace_document', save)
    monkeypatch.setattr('app.api.workspace_routes.log_interaction', logged)
    response = client.post('/workspaces/w-1/documents',data={'csrf_token':'valid','ocr_enabled':'true'},files={'document':('scan.pdf',b'%PDF-test','application/pdf')})
    assert response.status_code == 502
    assert response.json()['detail'] == 'ocr_incomplete'
    save.assert_not_awaited()
    assert logged.await_args.kwargs['technical_error']['stage'] == 'document_ocr'
    assert '%PDF-test' not in str(logged.await_args)


def test_ocr_reserves_ai_quota_before_generation(client, monkeypatch):
    import app.api.workspace_routes as routes
    monkeypatch.setattr(routes.settings, 'REVIEWER_DEMO_MODE', True)
    client.app.dependency_overrides[optional_user] = lambda: {'_id':'user-1','email_verified':True}
    monkeypatch.setattr(routes, 'get_workspace', AsyncMock(return_value={'documents': []}))
    quota = AsyncMock(return_value=False)
    monkeypatch.setattr('app.services.reviewer_demo.reserve_demo_budget', quota)
    ocr = AsyncMock(side_effect=AssertionError('quota denied'))
    monkeypatch.setattr(routes, 'extract_ocr_document', ocr)
    response = client.post('/workspaces/w-1/documents', data={'csrf_token':'valid','ocr_enabled':'true'}, files={'document':('scan.pdf',b'%PDF-test','application/pdf')})
    assert response.status_code == 429
    assert quota.await_args.args[:2] == ('user-1', 'ai')
    ocr.assert_not_awaited()


def test_admin_ocr_keeps_minute_limit_without_daily_quota(client, monkeypatch):
    import app.api.workspace_routes as routes
    from app.services.workspace_documents import ExtractedWorkspaceDocument, WorkspaceClause
    monkeypatch.setattr(routes.settings, 'REVIEWER_DEMO_MODE', True)
    client.app.dependency_overrides[optional_user] = lambda: {
        '_id': 'developer', 'email_verified': True, 'status': 'active', 'role': 'admin'}
    monkeypatch.setattr(routes, 'get_workspace', AsyncMock(return_value={'documents': []}))
    quota = AsyncMock(return_value=True)
    monkeypatch.setattr('app.services.reviewer_demo.reserve_demo_budget', quota)
    extracted = ExtractedWorkspaceDocument(
        document_id='a' * 24, filename='scan.pdf', file_type='pdf',
        media_type='application/pdf', sha256='a' * 64, size_bytes=9,
        extracted_characters=6, clauses=[WorkspaceClause(
            clause_id=f"{'a' * 24}-001", title='Điều 1', text='sample', order=1)])
    monkeypatch.setattr(routes, 'extract_ocr_document', AsyncMock(return_value=extracted))
    monkeypatch.setattr(routes, 'save_workspace_document', AsyncMock())
    monkeypatch.setattr(routes, 'log_interaction', AsyncMock())
    client.post('/workspaces/w-1/documents', data={'csrf_token':'valid','ocr_enabled':'true'},
                files={'document':('scan.pdf',b'%PDF-test','application/pdf')})
    assert quota.await_count == 1
    assert quota.await_args.kwargs == {'minute': True}


def test_original_download_is_owner_scoped_and_forces_attachment(client, monkeypatch):
    monkeypatch.setattr('app.api.workspace_routes.get_workspace', AsyncMock(return_value={'documents': []}))
    original = AsyncMock(return_value={'filename': 'hợp đồng.txt', 'original_bytes': b'private original'})
    monkeypatch.setattr('app.api.workspace_routes.get_workspace_original', original, raising=False)
    response = client.get('/workspaces/w-1/documents/doc-1/original')
    assert response.status_code == 200
    assert response.content == b'private original'
    assert response.headers['cache-control'] == 'no-store'
    assert response.headers['x-content-type-options'] == 'nosniff'
    assert response.headers['content-disposition'].startswith('attachment;')
    original.assert_awaited_once_with('w-1', 'doc-1', 'owner-a', user_id=None)
    monkeypatch.setattr('app.api.workspace_routes.get_workspace', AsyncMock(return_value=None))
    original.reset_mock()
    assert client.get('/workspaces/w-1/documents/doc-1/original').status_code == 404
    original.assert_not_awaited()


def test_document_clause_pin_resolves_text_server_side(client, monkeypatch) -> None:
    document_id = "a" * 24
    clause_id = f"{document_id}-001"
    workspace = {
        "workspace_id": "w-1",
        "documents": [
            {
                "document_id": document_id,
                "filename": "contract.txt",
                "clauses": [
                    {
                        "clause_id": clause_id,
                        "title": "Điều 1",
                        "text": "Server clause",
                        "page": None,
                    }
                ],
            }
        ],
        "evidence": [],
    }
    monkeypatch.setattr("app.api.workspace_routes.get_workspace", AsyncMock(return_value=workspace))
    pin = AsyncMock(return_value=True)
    monkeypatch.setattr("app.api.workspace_routes.pin_workspace_evidence", pin)

    response = client.post(
        f"/workspaces/w-1/documents/{document_id}/clauses/{clause_id}/pin",
        headers={"X-CSRF-Token": "valid"},
    )

    assert response.status_code == 200
    evidence = pin.await_args.args[1]
    assert evidence["original"].endswith("Server clause")
    assert evidence["workspace_document_id"] == document_id
    forged = client.post(
        f"/workspaces/w-1/documents/{document_id}/clauses/{document_id}-099/pin",
        headers={"X-CSRF-Token": "valid"},
    )
    assert forged.status_code == 422


def test_contract_review_uses_selected_server_clauses_and_legal_evidence(
    client, monkeypatch
) -> None:
    from app.services.workspace_documents import ContractFinding, ContractReviewResult

    document_id = "b" * 24
    clause_id = f"{document_id}-001"
    workspace = {
        "workspace_id": "w-1",
        "documents": [
            {
                "document_id": document_id,
                "filename": "agreement.docx",
                "clauses": [{"clause_id": clause_id, "title": "Điều 1", "text": "Server clause"}],
            }
        ],
        "evidence": [{"evidence_id": "ev-law", "original": "Điều luật", "citation": "Điều 1"}],
    }
    monkeypatch.setattr("app.api.workspace_routes.get_workspace", AsyncMock(return_value=workspace))
    generated = ContractReviewResult(
        findings=[
            ContractFinding(
                clause_id=clause_id,
                risk_level="review",
                issue="Cần đối chiếu",
                legal_evidence_ids=["ev-law"],
                recommendation="Kiểm tra thêm",
                support_state="evidence_linked",
            )
        ]
    )
    generate = AsyncMock(return_value=(generated, {"provider": "test", "model": "model"}))
    monkeypatch.setattr("app.api.workspace_routes.generate_contract_review", generate)
    save = AsyncMock(return_value=True)
    monkeypatch.setattr("app.api.workspace_routes.save_workspace_analysis", save)
    log = AsyncMock(return_value={"trace_id": "trace"})
    monkeypatch.setattr("app.api.workspace_routes.log_interaction", log)

    response = client.post(
        f"/workspaces/w-1/documents/{document_id}/review",
        data={"clause_ids": clause_id, "legal_evidence_ids": "ev-law"},
    )

    assert response.status_code == 200
    assert generate.await_args.args[0][0]["text"] == "Server clause"
    assert generate.await_args.args[1][0]["evidence_id"] == "ev-law"
    assert save.await_args.args[1]["kind"] == "contract_review"
    assert save.await_args.kwargs["required_document_id"] == document_id
    assert save.await_args.args[1]["admin_trace_status"] == "persisted"
    assert log.await_args.kwargs["retrieval_trace"]["mode"] == "user_document_review"
    assert log.await_args.kwargs['contexts'] == []
    assert 'agreement.docx' not in log.await_args.kwargs['user_query']
    assert 'Cần đối chiếu' not in log.await_args.kwargs['bot_response']

    workspace["evidence"].append(
        {
            "evidence_id": "ev-user",
            "source_kind": "user_document",
            "original": "Hợp đồng khác",
        }
    )
    invalid_law = client.post(
        f"/workspaces/w-1/documents/{document_id}/review",
        data={"clause_ids": clause_id, "legal_evidence_ids": "ev-user"},
    )
    assert invalid_law.status_code == 422
    assert generate.await_count == 1


def test_saved_source_search_is_owned_escaped_and_provider_free(client, monkeypatch):
    workspace = {"workspace_id": "w-1", "title": "Hồ sơ", "evidence": [], "analyses": [{"analysis_id": "a", "kind": "trusted_sources", "status": "ok", "result": {"sources": [{"url": "https://vanban.chinhphu.vn/?docid=1", "title": "Văn bản", "sha256": "hash", "text": "phụ cấp <img src=x onerror=alert(1)>", "pages": []}]}}]}
    get = AsyncMock(return_value=workspace)
    generate = AsyncMock()
    monkeypatch.setattr("app.api.workspace_routes.get_workspace", get)
    monkeypatch.setattr("app.api.workspace_routes.generate_selected_evidence_answer", generate)
    response = client.get("/workspaces/w-1", params={"source_query": "phụ cấp"})
    assert response.status_code == 200 and response.headers["cache-control"] == "no-store"
    assert "<mark>phụ cấp</mark>" in response.text
    assert "<img src=x" not in response.text and "&lt;img" in response.text
    get.assert_awaited_once_with("w-1", "owner-a", user_id=None)
    generate.assert_not_awaited()
    assert client.get("/workspaces/w-1", params={"source_query": "x" * 201}).status_code == 422
    get.return_value = None
    assert client.get("/workspaces/other", params={"source_query": "phụ cấp"}).status_code == 404


def test_workspace_paste_text_evidence_and_upload_ui_contract(client, monkeypatch):
    workspace = {
        "workspace_id": "w-1",
        "title": "Hồ sơ",
        "documents": [],
        "evidence": [],
        "analyses": [],
        "research_sources": [],
    }
    get_mock = AsyncMock(return_value=workspace)
    pin_mock = AsyncMock(return_value=True)
    monkeypatch.setattr("app.api.workspace_routes.get_workspace", get_mock)
    monkeypatch.setattr("app.api.workspace_routes.pin_workspace_evidence", pin_mock)

    page = client.get("/workspaces/w-1")
    assert page.status_code == 200
    assert "data-upload-status" in page.text
    assert "data-upload-file-hint" in page.text
    assert "data-paste-source" in page.text
    assert "data-workspace-corpus-search" in page.text

    import re

    match = re.search(r'name="csrf_token"\s+value="([^"]+)"', page.text)
    assert match is not None
    csrf = match.group(1)

    ok_res = client.post(
        "/workspaces/w-1/evidence/text",
        data={
            "csrf_token": csrf,
            "title": "Khoản 1 Điều 36 Bộ luật Lao động 2019",
            "content": (
                "Người sử dụng lao động có quyền đơn phương chấm dứt hợp đồng lao động "
                "trong trường hợp người lao động thường xuyên không hoàn thành công việc "
                "theo hợp đồng lao động."
            ),
            "note": "Căn cứ chấm dứt hợp đồng",
            "source_url": "https://vbpl.vn/tw/Pages/vbpq-toanvan.aspx?ItemID=139376",
        },
    )
    assert ok_res.status_code == 200
    payload = ok_res.json()
    assert payload["status"] == "pinned"
    assert payload["evidence"]["extraction_method"] == "user_pasted_text"
    assert payload["evidence"]["source_kind"] == "user_document"
    pin_mock.assert_awaited_once()

    bad_url = client.post(
        "/workspaces/w-1/evidence/text",
        data={
            "csrf_token": csrf,
            "title": "Điều 36 Bộ luật Lao động 2019",
            "content": "Người sử dụng lao động có quyền đơn phương chấm dứt hợp đồng lao động theo quy định pháp luật.",
            "source_url": "javascript:alert(1)",
        },
    )
    assert bad_url.status_code == 422
    assert bad_url.json()["detail"] == "invalid_source_url"

    junk = client.post(
        "/workspaces/w-1/evidence/text",
        data={
            "csrf_token": csrf,
            "title": "Bài tập về nhà môn Toán",
            "content": "Giải phương trình bậc hai x^2 - 5x + 6 = 0 và tính diện tích tam giác cân có cạnh đáy 6cm.",
        },
    )
    assert junk.status_code == 422
    assert junk.json()["detail"] == "non_legal_document"

    junk_no_title = client.post(
        "/workspaces/w-1/evidence/text",
        data={
            "csrf_token": csrf,
            "title": "",
            "content": "Giải phương trình bậc hai x^2 - 5x + 6 = 0 và tính diện tích tam giác cân.",
        },
    )
    assert junk_no_title.status_code == 422
    assert junk_no_title.json()["detail"] == "non_legal_document"

    pin_mock.return_value = False
    dup = client.post(
        "/workspaces/w-1/evidence/text",
        data={
            "csrf_token": csrf,
            "title": "Khoản 1 Điều 36 Bộ luật Lao động 2019",
            "content": (
                "Người sử dụng lao động có quyền đơn phương chấm dứt hợp đồng lao động "
                "trong trường hợp người lao động thường xuyên không hoàn thành công việc "
                "theo hợp đồng lao động."
            ),
        },
    )
    assert dup.status_code == 409
    assert dup.json()["detail"] == "duplicate_evidence"

    get_mock.return_value = None
    missing = client.post(
        "/workspaces/missing/evidence/text",
        data={
            "csrf_token": csrf,
            "title": "Điều 1 Luật",
            "content": "Quy định pháp luật về hợp đồng lao động.",
        },
    )
    assert missing.status_code == 404




def test_workspace_guided_deep_research_studio_ui_contract(client, monkeypatch):
    import re

    workspace = {
        "workspace_id": "w-1",
        "title": "Hồ sơ Giao thông",
        "description": "Các hành vi vi phạm đường bộ phổ biến",
        "documents": [],
        "evidence": [],
        "analyses": [],
        "research_sources": [],
    }
    monkeypatch.setattr("app.api.workspace_routes.get_workspace", AsyncMock(return_value=workspace))
    monkeypatch.setattr(client.app.state, "free_web_research_enabled", True, raising=False)

    page = client.get("/workspaces/w-1")
    assert page.status_code == 200
    assert 'id="editable-research-plan"' in page.text
    assert 'id="deep-research-live-progress"' in page.text
    assert 'id="deep-research-report-stage"' in page.text
    assert "data-deep-research-followup" in page.text
    assert "data-preview-research-plan" in page.text
    assert "data-studio-drawer-tab" in page.text
    assert "data-source-addon-tab" in page.text
    assert "data-quick-tool" in page.text
    assert 'id="research-checkpoint-bar"' in page.text
    assert "data-include-corpus-search" in page.text
    assert '<section class="case-main" data-workspace-panel="analysis reports">' in page.text
    assert '<div class="source-addons-hub" data-workspace-panel="sources">' in page.text
    report_tag = re.search(r'<section\b[^>]*\bid="deep-research-report-stage"[^>]*>', page.text)
    assert report_tag is not None and " hidden" in report_tag.group(0)
    for panel_id, addon_name in (
        ("documents", "documents"),
        ("paste-source", "paste"),
        ("corpus-search", "corpus"),
        ("workspace-source-library", "library"),
    ):
        opening = re.search(rf'<section\b[^>]*\bid="{panel_id}"[^>]*>', page.text)
        assert opening is not None, f"Missing section #{panel_id}"
        tag = opening.group(0)
        assert f'data-source-addon-panel="{addon_name}"' in tag
        assert " hidden" in tag
        assert "data-workspace-panel=" not in tag
    assert re.search(r"\s(?:style|on[a-z]+)=", page.text, re.I) is None
    scripts = re.findall(r"<script\b([^>]*)>", page.text, re.I)
    assert all('src="' in attrs or 'type="application/json"' in attrs for attrs in scripts)

    workspace["analyses"] = [
        {
            "analysis_id": "rep-1",
            "kind": "research_report",
            "question": "Các hành vi vi phạm đường bộ phổ biến",
            "status": "ok",
            "markdown": "## Tóm tắt\nÁp dụng NĐ 168 [1].\n\n| Lỗi | Phạt |\n| --- | --- |\n| Đèn đỏ | 18-20tr [1] |",
            "evidence_snapshot": [
                {
                    "evidence_id": "ev-168",
                    "citation": "Nghị định 168/2024/NĐ-CP",
                    "excerpt": "Phạt tiền...",
                    "source_url": "https://congbao.chinhphu.vn/168.htm",
                }
            ],
        }
    ]
    with_report = client.get("/workspaces/w-1")
    assert with_report.status_code == 200
    visible_tag = re.search(r'<section\b[^>]*\bid="deep-research-report-stage"[^>]*>', with_report.text)
    assert visible_tag is not None and " hidden" not in visible_tag.group(0)
    assert '<table class="report-table">' in with_report.text
    assert 'href="#report-source-ev-168"' in with_report.text
