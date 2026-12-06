from fastapi import FastAPI
from fastapi.testclient import TestClient
import json
from app.api.dependencies import require_admin


def test_evaluation_artifacts_do_not_depend_on_working_directory(monkeypatch, tmp_path):
    from app.api import evaluation_lab_routes as routes
    monkeypatch.chdir(tmp_path)
    assert routes.CURRENT_ANSWER_RUN.is_absolute()
    assert (routes.CURRENT_ANSWER_RUN / 'manifest.json').is_file()


def test_evaluation_lab_route_renders_artifact_provenance(monkeypatch) -> None:
    from app.api.evaluation_lab_routes import router

    monkeypatch.setattr(
        "app.api.evaluation_lab_routes.load_evaluation_lab",
        lambda _path, case_id=None: {
            "status": "available",
            "boundary": "bounded",
            "provenance": {"run_id": "run-1", "git_dirty": True},
            "deterministic_metrics": {},
            "ragas_metrics": {},
            "cases": [],
            "case": None,
        },
    )
    app = FastAPI()
    app.include_router(router)

    response = TestClient(app).get("/evaluation-lab")

    assert response.status_code == 200
    assert "run-1" in response.text
    assert "Git dirty" in response.text
    assert 'aria-label="Điều hướng quản trị"' not in response.text


def test_admin_evaluations_requires_admin_and_confines_run_paths(monkeypatch, tmp_path):
    import app.api.evaluation_lab_routes as routes

    run = tmp_path / "run-1"
    run.mkdir()
    (run / "manifest.json").write_text('{"run_id":"run-1"}')
    (run / "answer_results.json").write_text(
        json.dumps([{"case_id": "a", "status": "ok", "metrics": {"token_f1": 0.25}}])
    )
    monkeypatch.setattr(routes, "RUNS_ROOT", tmp_path)
    app = FastAPI()
    app.include_router(routes.router)
    client = TestClient(app)
    assert client.get("/admin/evaluations").status_code in {401, 403}
    app.dependency_overrides[require_admin] = lambda: {"role": "admin"}
    result = client.get("/admin/evaluations?run=run-1&case=a")
    assert result.status_code == 200
    assert result.headers["cache-control"] == "no-store"
    assert "0.2500" in result.text and "run-1" in result.text
    assert 'href="/admin/evaluations" aria-current="page"' in result.text
    assert 'aria-label="Điều hướng quản trị"' in result.text
    assert (
        client.get("/admin/evaluations", params={"run": "../secret"}).status_code == 404
    )
    assert client.get("/admin/evaluations?run=missing").status_code == 404


def test_admin_evaluations_reports_unreadable_catalog(monkeypatch):
    import app.api.evaluation_lab_routes as routes

    def unavailable():
        raise OSError("private filesystem path")

    monkeypatch.setattr(routes, "_available_runs", unavailable)
    app = FastAPI()
    app.dependency_overrides[require_admin] = lambda: {"role": "admin"}
    app.include_router(routes.router)
    response = TestClient(app).get("/admin/evaluations")
    assert response.status_code == 503
    assert "run_catalog_unavailable" in response.text
    assert "private filesystem path" not in response.text
    assert response.headers["cache-control"] == "no-store"


def test_public_evaluation_lab_supports_selecting_saved_run_and_rejects_traversal(
    monkeypatch, tmp_path
) -> None:
    import app.api.evaluation_lab_routes as routes

    run = tmp_path / "run-v4"
    run.mkdir()
    (run / "manifest.json").write_text('{"run_id":"run-v4"}', encoding="utf-8")
    (run / "answer_results.json").write_text(
        json.dumps([{"case_id": "a", "status": "ok", "metrics": {"token_f1": 0.35}}]),
        encoding="utf-8",
    )
    monkeypatch.setattr(routes, "RUNS_ROOT", tmp_path)

    app = FastAPI()
    app.include_router(routes.router)
    client = TestClient(app)

    res = client.get("/evaluation-lab?run=run-v4")
    assert res.status_code == 200
    assert "run-v4" in res.text
    assert "0.3500" in res.text
    assert '<select id="evaluation-run" name="run">' in res.text

    assert client.get("/evaluation-lab", params={"run": "../secret"}).status_code == 404
    assert client.get("/evaluation-lab?run=missing").status_code == 404


def test_public_evaluation_lab_never_exposes_live_user_queries(monkeypatch) -> None:
    import app.api.evaluation_lab_routes as routes

    called = False

    async def fake_live_logs(limit: int = 15):
        nonlocal called
        called = True
        return [
            {
                "trace_id": "t-secret",
                "timestamp_text": "06/12/2026 10:00 UTC",
                "user_query": "Bi mat tranh chap ly hon cua khach hang A",
                "observed_provider": "gemini",
                "observed_model": "gemini-2.5-flash",
                "context_count": 2,
                "faithfulness": None,
                "answer_relevance": None,
                "ragas_status": "pending",
            }
        ]

    monkeypatch.setattr(routes, "_load_recent_live_logs", fake_live_logs)
    monkeypatch.setattr(
        routes,
        "load_evaluation_lab",
        lambda _path, case_id=None: {
            "status": "available",
            "boundary": "bounded",
            "provenance": {"run_id": "run-1", "git_dirty": False},
            "deterministic_metrics": {},
            "ragas_metrics": {},
            "cases": [],
            "case": None,
        },
    )
    app = FastAPI()
    app.include_router(routes.router)
    res = TestClient(app).get("/evaluation-lab")
    assert res.status_code == 200
    assert called is False
    assert "Bi mat tranh chap ly hon cua khach hang A" not in res.text
    assert 'aria-label="Nhật ký tương tác trực tiếp"' not in res.text
