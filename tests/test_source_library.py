from datetime import datetime, timezone
from unittest.mock import AsyncMock

from fastapi import FastAPI
from fastapi.testclient import TestClient


def test_library_counts_readable_unique_pages_without_merging_versions():
    from app.services.workspace_presenter import source_library

    def read(identifier, digest, pages):
        return {
            "analysis_id": identifier,
            "kind": "trusted_sources",
            "result": {
                "sources": [
                    {
                        "url": "https://vanban.chinhphu.vn/?docid=1",
                        "title": "Law",
                        "document_sha256": digest,
                        "page_count": 4,
                        "pages": pages,
                    }
                ]
            },
        }

    result = source_library(
        {
            "analyses": [
                read("a", "v1", [{"page": 1, "text": "One"}, {"page": 2, "text": ""}]),
                read(
                    "b",
                    "v1",
                    [{"page": 1, "text": "One"}, {"page": 3, "text": "Three"}],
                ),
                read("c", "v2", [{"page": 4, "text": "Four"}]),
            ]
        }
    )
    assert len(result) == 2
    old = next(row for row in result if row["document_sha256"] == "v1")
    assert old["read_pages"] == [1, 3]
    assert old["missing_pages"] == [2, 4]
    assert old["readable_count"] == 2
    assert old["unread_pages"] == [4]
    assert old["unreadable_pages"] == [2]
    assert len(old["reads"]) == 2


def test_reopen_source_is_owned_and_never_refetches(monkeypatch):
    import app.api.trusted_source_routes as routes

    app = FastAPI()
    app.include_router(routes.router)
    routes.limiter._storage.reset()
    app.dependency_overrides[routes.optional_user] = lambda: {"_id": "owner"}
    saved = {
        "analysis_id": "a",
        "kind": "trusted_sources",
        "status": "ok",
        "result": {
            "sources": [
                {
                    "url": "https://vanban.chinhphu.vn/a",
                    "title": "Saved source",
                    "text": "Exact saved body",
                }
            ]
        },
    }
    saved["created_at"] = datetime.now(timezone.utc)
    owned = AsyncMock(
        return_value=({"workspace_id": "w", "analyses": [saved]}, "c", "owner")
    )
    monkeypatch.setattr(routes, "_owned_workspace", owned)
    reader = AsyncMock()
    monkeypatch.setattr(routes, "read_source", reader)
    response = TestClient(app).get("/workspaces/w/sources/a")
    assert response.status_code == 200
    assert "Exact saved body" in response.text
    assert response.headers["cache-control"] == "no-store"
    reader.assert_not_awaited()
    owned.assert_awaited_once()
    assert TestClient(app).get("/workspaces/w/sources/missing").status_code == 404



def test_pin_accepts_browser_line_endings_but_preserves_saved_quote(monkeypatch):
    import app.api.trusted_source_routes as routes
    from app.services.trusted_source_reader import official_evidence_id

    app = FastAPI()
    app.include_router(routes.router)
    routes.limiter._storage.reset()
    app.dependency_overrides[routes.optional_user] = lambda: {"_id": "owner"}
    app.dependency_overrides[routes.verify_csrf] = lambda: "csrf"
    source = {"url": "https://vanban.chinhphu.vn/a", "title": "Source",
              "text": "Before\nExact\nquote\nAfter", "sha256": "hash",
              "retrieved_at": "2026-09-14"}
    monkeypatch.setattr(routes, "_owned_workspace", AsyncMock(return_value=(
        {"analyses": [{"analysis_id": "a", "kind": "trusted_sources",
                       "result": {"sources": [source]}}]}, "client", "owner")))
    pin = AsyncMock(return_value=True)
    monkeypatch.setattr(routes, "pin_workspace_evidence", pin)
    client = TestClient(app)
    response = client.post("/workspaces/w/sources/pin", data={
        "analysis_id": "a", "source_index": "0", "quote": "Exact\r\nquote"})
    assert response.status_code == 200
    evidence = pin.await_args.args[1]
    assert evidence["original"] == "Exact\nquote"
    assert evidence["evidence_id"] == official_evidence_id(source, "Exact\nquote")
    pin.reset_mock()
    response = client.post("/workspaces/w/sources/pin", data={
        "analysis_id": "a", "source_index": "0", "quote": "Exact quote"})
    assert response.status_code == 422
    pin.assert_not_awaited()



def test_library_deduplicates_html_url_reads_while_preserving_pdf_versions():
    from app.services.workspace_presenter import source_library

    result = source_library(
        {
            "analyses": [
                {
                    "analysis_id": "a1",
                    "kind": "trusted_sources",
                    "result": {
                        "sources": [
                            {
                                "url": "https://bocongan.gov.vn/tin/1",
                                "title": "Trang HTML",
                                "document_sha256": "html-hash-1",
                                "retrieved_at": "2026-11-24T05:00:00+00:00",
                            },
                            {
                                "url": "https://congbao.chinhphu.vn/a.pdf",
                                "title": "PDF 1",
                                "document_sha256": "pdf-hash-1",
                                "page_count": 5,
                                "pages": [{"page": 1, "text": "One"}],
                            },
                        ]
                    },
                },
                {
                    "analysis_id": "a2",
                    "kind": "trusted_sources",
                    "result": {
                        "sources": [
                            {
                                "url": "https://bocongan.gov.vn/tin/1#top",
                                "title": "Trang HTML",
                                "document_sha256": "html-hash-2",
                                "retrieved_at": "2026-11-24T05:05:00+00:00",
                            },
                            {
                                "url": "https://congbao.chinhphu.vn/a.pdf",
                                "title": "PDF 2",
                                "document_sha256": "pdf-hash-2",
                                "page_count": 5,
                                "pages": [{"page": 1, "text": "Two"}],
                            },
                        ]
                    },
                },
            ]
        }
    )

    html_cards = [row for row in result if "bocongan.gov.vn" in row["url"]]
    pdf_cards = [row for row in result if "congbao.chinhphu.vn" in row["url"]]
    assert len(html_cards) == 1
    assert len(html_cards[0]["reads"]) == 2
    assert len(pdf_cards) == 2



def test_pin_source_auto_selects_relevant_excerpt_and_is_idempotent(monkeypatch):
    import app.api.trusted_source_routes as routes

    app = FastAPI()
    app.include_router(routes.router)
    routes.limiter._storage.reset()
    app.dependency_overrides[routes.optional_user] = lambda: {"_id": "owner"}
    app.dependency_overrides[routes.verify_csrf] = lambda: "csrf"
    long_text = (
        "Giới thiệu chung về quản lý nhà nước.\n\n"
        + ("Quy định nền về quy chuẩn kỹ thuật. " * 25)
        + "\n\nĐiều 6. Mức phạt đối với vi phạm nồng độ cồn khi lái xe máy từ 2 đến 10 triệu đồng."
    )
    source = {
        "url": "https://bocongan.gov.vn/p/168",
        "title": "Nghị định 168/2024/NĐ-CP",
        "document_number": "168/2024/NĐ-CP",
        "text": long_text,
        "sha256": "hash-168",
        "retrieved_at": "2026-11-24T06:00:00+00:00",
        "pages": [],
    }
    workspace_doc = {
        "evidence": [],
        "analyses": [{"analysis_id": "a", "kind": "trusted_sources", "result": {"sources": [source]}}],
    }
    monkeypatch.setattr(routes, "_owned_workspace", AsyncMock(return_value=(workspace_doc, "client", "owner")))
    pin = AsyncMock(return_value=True)
    monkeypatch.setattr(routes, "pin_workspace_evidence", pin)
    client = TestClient(app)

    res = client.post(
        "/workspaces/w/sources/pin-auto",
        data={"analysis_id": "a", "source_index": "0", "question": "nồng độ cồn"},
    )
    assert res.status_code == 200
    assert res.headers["cache-control"] == "no-store"
    payload = res.json()
    assert payload["status"] == "pinned"
    assert payload["already_pinned"] is False
    evidence = pin.await_args.args[1]
    assert evidence["excerpt"] in long_text
    assert len(evidence["excerpt"]) <= 2800
    assert "nồng độ cồn" in evidence["excerpt"]

    # Idempotent when already pinned in workspace (< 100 evidence items)
    pin.return_value = False
    dup_res = client.post(
        "/workspaces/w/sources/pin-auto",
        data={"analysis_id": "a", "source_index": "0", "question": "nồng độ cồn"},
    )
    assert dup_res.status_code == 200
    assert dup_res.json()["already_pinned"] is True

    # Workspace evidence cap returns 409
    workspace_doc["evidence"] = [{"evidence_id": f"e-{i}"} for i in range(100)]
    cap_res = client.post(
        "/workspaces/w/sources/pin-auto",
        data={"analysis_id": "a", "source_index": "0", "question": "nồng độ cồn"},
    )
    assert cap_res.status_code == 409
