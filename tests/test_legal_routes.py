from types import SimpleNamespace

from fastapi import FastAPI
from fastapi.testclient import TestClient


def test_v3_browser_uses_packaged_v3_data_paths(monkeypatch) -> None:
    from pathlib import Path

    from app.services import legal_browser

    captured = {}

    def store(path):
        captured["content"] = path
        return object()

    def index(*, store, path, dataset_revision):
        captured["fts"] = path
        return object()

    monkeypatch.setattr(legal_browser, "ContentStore", store)
    monkeypatch.setattr(legal_browser, "LegalFtsIndex", index)
    legal_browser.LegalBrowser.from_settings(
        SimpleNamespace(
            APP_ENV="production",
            USE_LEGACY_FREE_PIPELINE=False,
            CONTENT_STORE_PATH=Path("full.sqlite3"),
            LEGAL_FTS_PATH=Path("full-fts.sqlite3"),
            V3_CONTENT_STORE_PATH=Path("data/v3/content_store.sqlite3"),
            V3_LEGAL_FTS_PATH=Path("data/v3/legal_fts.sqlite3"),
            DATASET_REVISION="rev",
        )
    )

    assert captured == {
        "content": Path("data/v3/content_store.sqlite3"),
        "fts": Path("data/v3/legal_fts.sqlite3"),
    }


def test_serverless_browser_uses_supabase_instead_of_local_files(monkeypatch) -> None:
    from app.services import legal_browser

    captured = {}
    remote_store = object()

    def supabase_store(*, url, publishable_key):
        captured.update(url=url, publishable_key=publishable_key)
        return remote_store

    monkeypatch.setattr(legal_browser, "SupabaseLegalStore", supabase_store)
    browser = legal_browser.LegalBrowser.from_settings(
        SimpleNamespace(
            SERVERLESS_ONLINE_ONLY=True,
            SUPABASE_URL="https://project.supabase.co",
            SUPABASE_PUBLISHABLE_KEY="publishable-test",
            USE_LEGACY_FREE_PIPELINE=False,
        )
    )

    assert captured == {
        "url": "https://project.supabase.co",
        "publishable_key": "publishable-test",
    }
    assert browser._store is remote_store
    assert browser._index is remote_store


def _client(monkeypatch, *, source_url="https://example.gov.vn/7"):
    import app.api.legal_routes as routes
    from unittest.mock import AsyncMock
    monkeypatch.setattr(routes, "registry_records_batch", AsyncMock(return_value=[]))

    result = SimpleNamespace(
        document_id=7,
        document_number="45/2019/QH14",
        title="Bộ luật Lao động 2019",
        source_url=source_url,
        legal_type="Bộ luật",
        issuing_authority="Quốc hội",
        issuance_date="2019-11-20",
    )
    document = SimpleNamespace(metadata=result, content="Điều 25. Thời gian thử việc")
    browser = SimpleNamespace(
        search=lambda query, limit: [result] if query else [],
        get_document=lambda document_id: document if document_id == 7 else None,
    )
    monkeypatch.setattr(routes, "browser", browser)
    app = FastAPI()
    app.include_router(routes.router)
    return TestClient(app)


def test_search_page_links_to_document_detail(monkeypatch) -> None:
    client = _client(monkeypatch)

    response = client.get("/search?q=lao+dong")

    assert response.status_code == 200
    assert "Bộ luật Lao động 2019" in response.text
    assert 'href="/documents/7"' in response.text


def test_metadata_search_paginates_and_preserves_query(monkeypatch) -> None:
    import app.api.legal_routes as routes

    client = _client(monkeypatch)
    result = routes.browser.search("x", 20)[0]
    records = [SimpleNamespace(**{**vars(result), "document_id": number}) for number in range(45)]
    routes.browser.search = lambda query, limit, offset=0, filters=None: records[offset : offset + limit]

    first = client.get("/search?q=Bo+luat&sort=newest")
    second = client.get("/search?q=Bo+luat&sort=newest&offset=20")
    last = client.get("/search?q=Bo+luat&sort=newest&offset=40")

    assert first.status_code == second.status_code == last.status_code == 200
    assert 'href="/documents/0"' in first.text
    assert 'offset=20' in first.text and 'sort=newest' in first.text
    assert 'href="/documents/20"' in second.text and 'href="/documents/0"' not in second.text
    assert 'offset=40' in second.text and 'Trang trước' in second.text
    assert 'href="/documents/40"' in last.text and 'href="/documents/20"' not in last.text
    assert 'Trang tiếp' not in last.text and 'Trang trước' in last.text


def test_reader_pin_resolves_source_on_server_and_checks_workspace_owner(monkeypatch):
    from unittest.mock import AsyncMock
    from app.api import workspace_routes
    from app.api.dependencies import verify_csrf
    from app.api.legal_routes import router
    _client(monkeypatch)
    app = FastAPI()
    app.include_router(router)
    app.dependency_overrides[verify_csrf] = lambda: "ok"
    monkeypatch.setattr(workspace_routes, "get_workspace", AsyncMock(return_value={}))
    save = AsyncMock(return_value=True)
    monkeypatch.setattr(workspace_routes, "pin_workspace_evidence", save)
    client = TestClient(app)
    response = client.post("/documents/7/sections/section-1/pin", data={"workspace_id": "w-1", "note": "Check current version"})
    assert response.status_code == 200
    evidence = save.await_args.args[1]
    assert evidence["document_id"] == 7
    assert evidence["excerpt"] == "Điều 25. Thời gian thử việc"
    assert evidence["note"] == "Check current version"
    monkeypatch.setattr(workspace_routes, "get_workspace", AsyncMock(return_value=None))
    assert client.post("/documents/7/sections/section-1/pin", data={"workspace_id": "other"}).status_code == 404


def test_document_page_has_source_and_validity_warning(monkeypatch) -> None:
    client = _client(monkeypatch)

    response = client.get("/documents/7")

    assert response.status_code == 200
    assert "Điều 25. Thời gian thử việc" in response.text
    assert 'href="https://example.gov.vn/7"' in response.text
    assert "chưa xác minh tình trạng hiệu lực" in response.text
    assert client.get("/documents/999").status_code == 404


def test_reader_outline_preserves_source_and_escapes_markup(monkeypatch):
    client = _client(monkeypatch)
    import app.api.legal_routes as routes

    document = routes.browser.get_document(7)
    document.content = (
        "Mở đầu\nĐiều 1. Phạm vi\n<script>alert(1)</script>\nĐiều 2. Áp dụng\nNội dung"
    )
    response = client.get("/documents/7")
    assert 'href="#section-1"' in response.text
    assert 'id="section-2"' in response.text
    assert (
        "&lt;script&gt;" in response.text
        and "<script>alert(1)</script>" not in response.text
    )
    sections = routes.document_sections(document.content)
    assert "".join(row["text"] for row in sections) == document.content


def test_document_page_suppresses_non_http_source_url(monkeypatch) -> None:
    client = _client(monkeypatch, source_url="javascript:alert(1)")

    response = client.get("/documents/7")

    assert response.status_code == 200
    assert "javascript:" not in response.text


def test_privacy_and_terms_pages_are_public(monkeypatch) -> None:
    client = _client(monkeypatch)

    privacy = client.get("/privacy")
    terms = client.get("/terms")

    assert privacy.status_code == 200
    assert "Truy vấn pháp luật có thể chứa dữ liệu nhạy cảm" in privacy.text
    assert terms.status_code == 200
    assert "không thay thế tư vấn pháp lý" in terms.text


def _registry_event():
    return {'state': 'published', 'reviewed_at': '2026-09-20T00:00:00+00:00',
            'assertions': [{'event_kind': 'repeal', 'effective_date': '2025-01-01',
                'document_number': 'B/2024', 'target_document_number': '45/2019/QH14',
                'scope': 'whole_document', 'exact_quote': 'Unit test event, not a real legal finding.',
                'source_url': 'https://vanban.chinhphu.vn/?docid=1'}]}


def test_reader_projects_registry_at_requested_date(monkeypatch):
    from unittest.mock import AsyncMock
    import app.api.legal_routes as routes
    client = _client(monkeypatch)
    lookup = AsyncMock(return_value=[_registry_event()])
    monkeypatch.setattr(routes, 'registry_records_batch', lookup, raising=False)
    before = client.get('/documents/7?as_of=2024-12-31')
    after = client.get('/documents/7?as_of=2025-01-01')
    assert before.status_code == after.status_code == 200
    assert 'Có sự kiện bãi bỏ' not in before.text
    assert 'Có sự kiện bãi bỏ' in after.text
    assert 'as_of=2025-01-01' in after.text
    assert 'lịch sử đầy đủ' in after.text
    assert 'Unit test event' not in after.text


def test_search_registry_is_batched_and_preserves_date(monkeypatch):
    from unittest.mock import AsyncMock
    import app.api.legal_routes as routes
    client = _client(monkeypatch)
    lookup = AsyncMock(return_value=[_registry_event()])
    monkeypatch.setattr(routes, 'registry_records_batch', lookup, raising=False)
    response = client.get('/search?q=lao&as_of=2025-01-01')
    assert response.status_code == 200
    assert 'Có sự kiện bãi bỏ' in response.text
    assert '/documents/7?as_of=2025-01-01' in response.text
    lookup.assert_awaited_once_with(['45/2019/QH14'])


def test_registry_outage_preserves_reader_without_claiming_empty_history(monkeypatch, caplog):
    from unittest.mock import AsyncMock
    import app.api.legal_routes as routes
    from app.legal_registry_database import RegistryUnavailable
    client = _client(monkeypatch)
    monkeypatch.setattr(routes, 'registry_records_batch', AsyncMock(side_effect=RegistryUnavailable()), raising=False)
    response = client.get('/documents/7')
    assert response.status_code == 200
    assert 'Điều 25. Thời gian thử việc' in response.text
    assert 'Không đọc được registry' in response.text
    assert 'Chưa có sự kiện đã duyệt' not in response.text
    assert 'RegistryUnavailable' in caplog.text


def test_invalid_as_of_stops_registry_lookup(monkeypatch):
    from unittest.mock import AsyncMock
    import app.api.legal_routes as routes
    client = _client(monkeypatch)
    lookup = AsyncMock(return_value=[])
    monkeypatch.setattr(routes, 'registry_records_batch', lookup, raising=False)
    assert client.get('/documents/7?as_of=2025-02-30').status_code == 422
    assert client.get('/search?as_of=20250101').status_code == 422
    lookup.assert_not_awaited()


def test_search_explains_registry_limits_once_for_multiple_results(monkeypatch):
    import app.api.legal_routes as routes
    client = _client(monkeypatch)
    result = routes.browser.search('law', 20)[0]
    routes.browser.search = lambda query, limit: [result, result]
    response = client.get('/search?q=law')
    assert response.status_code == 200
    assert response.text.count('Sổ hiệu lực chưa có lịch sử đầy đủ') == 1
    assert response.text.count('Xem lịch sử và căn cứ kiểm chứng') == 2


def test_search_backend_outage_renders_safe_recovery_without_registry(monkeypatch):
    from unittest.mock import AsyncMock
    from urllib.parse import urlencode
    import app.api.legal_routes as routes
    client = _client(monkeypatch)
    def offline(*args, **kwargs):
        raise routes.LegalBrowserBackendError('backend offline')
    routes.browser.search = offline
    lookup = AsyncMock(return_value=[])
    monkeypatch.setattr(routes, 'registry_records_batch', lookup)
    query = '<script>alert(1)</script>'
    response = client.get('/search', params={'q': query})
    assert response.status_code == 503
    assert response.headers['content-type'].startswith('text/html')
    assert response.headers['cache-control'] == 'no-store'
    assert '/workspaces?' + urlencode({'question': query}) in response.text
    assert '<script>alert(1)</script>' not in response.text
    assert 'nguồn chính thức' in response.text
    lookup.assert_not_awaited()


def test_missing_body_index_offers_explicit_metadata_search(monkeypatch):
    import app.api.legal_routes as routes
    client = _client(monkeypatch)
    def missing(*args, **kwargs):
        raise routes.BodySearchUnavailable('missing index')
    routes.browser.search_body = missing
    response = client.get('/search?q=trial&scope=body')
    assert response.status_code == 503
    assert response.headers['content-type'].startswith('text/html')
    assert 'chỉ mục toàn văn' in response.text
    assert 'href="/search?q=trial"' in response.text


def test_reader_outage_is_html_with_retry_and_saved_source_action(monkeypatch):
    import app.api.legal_routes as routes
    client = _client(monkeypatch)
    def offline(*args, **kwargs):
        raise routes.LegalBrowserBackendError('backend offline')
    routes.browser.get_document = offline
    response = client.get('/documents/7?as_of=2026-01-01')
    assert response.status_code == 503
    assert response.headers['content-type'].startswith('text/html')
    assert 'href="/documents/7?as_of=2026-01-01"' in response.text
    assert 'href="/workspaces"' in response.text
    assert 'Chưa tải được văn bản' in response.text


def test_empty_search_keeps_200_and_offers_explicit_official_research(monkeypatch):
    import re
    from urllib.parse import urlsplit, parse_qs
    from html import unescape
    import app.api.legal_routes as routes
    client = _client(monkeypatch)
    routes.browser.search = lambda query, limit: []
    response = client.get('/search', params={'q': '68/2026/TT-BXD'})
    assert response.status_code == 200
    match = re.search(r'href="(/workspaces\?question=[^"]+)"', response.text)
    assert match is not None
    assert parse_qs(urlsplit(unescape(match.group(1))).query)['question'] == ['68/2026/TT-BXD']
    assert 'Chuyển câu hỏi sang hồ sơ' in response.text

    assert "Registry chưa có lịch sử đầy đủ" not in response.text


def test_search_and_reader_expose_datalists_optional_as_of_outline_filter_and_window_pin(monkeypatch):
    from unittest.mock import AsyncMock
    from app.api import workspace_routes
    from app.api.dependencies import verify_csrf
    import app.api.legal_routes as routes

    client = _client(monkeypatch)
    search_html = client.get("/search?q=lao").text
    assert 'id="legal-type-options"' in search_html
    assert 'id="authority-options"' in search_html
    assert "(chọn hoặc nhập)" in search_html
    assert 'name="as_of" value="' in search_html
    assert "required" not in search_html.split('name="as_of"')[1].split(">")[0]

    long_article = "Điều 10. Điều khoản rất dài\n" + ("Khoản chi tiết hợp đồng. " * 220)
    assert len(long_article) > 5000
    doc = routes.browser.get_document(7)
    doc.content = long_article

    reader_resp = client.get("/documents/7")
    assert reader_resp.status_code == 200
    assert "data-outline-search" in reader_resp.text
    assert 'name="window_start"' in reader_resp.text
    assert "required" not in reader_resp.text.split('name="as_of"')[1].split(">")[0]

    app = FastAPI()
    app.include_router(routes.router)
    app.dependency_overrides[verify_csrf] = lambda: "ok"
    monkeypatch.setattr(workspace_routes, "get_workspace", AsyncMock(return_value={}))
    save = AsyncMock(return_value=True)
    monkeypatch.setattr(workspace_routes, "pin_workspace_evidence", save)
    pin_client = TestClient(app)

    pin_resp = pin_client.post(
        "/documents/7/sections/section-1/pin",
        data={"workspace_id": "w-1", "note": "Đoạn 2", "window_start": "3500"},
    )
    assert pin_resp.status_code == 200
    pinned = save.await_args.args[1]
    assert pinned["excerpt"] == long_article[3500 : 3500 + 4000]
    assert "· đoạn 2" in pinned["citation"]


def test_api_legal_search_returns_metadata_and_body_json(monkeypatch):
    import app.api.legal_routes as routes

    client = _client(monkeypatch)
    empty = client.get("/api/legal/search", params={"q": "   "})
    assert empty.status_code == 200
    assert empty.headers["cache-control"] == "no-store"
    assert empty.json()["results"] == []

    meta = client.get("/api/legal/search", params={"q": "lao", "scope": "metadata", "limit": 5})
    assert meta.status_code == 200
    assert meta.headers["cache-control"] == "no-store"
    payload = meta.json()
    assert payload["results"][0]["document_id"] == 7
    assert payload["results"][0]["document_number"] == "45/2019/QH14"

    routes.browser.search_body = lambda query, filters=None, limit=8, offset=0: [
        {
            "document_id": 7,
            "document_number": "45/2019/QH14",
            "title": "Bộ luật Lao động 2019",
            "legal_type": "Bộ luật",
            "issuing_authority": "Quốc hội",
            "issuance_date": "2019-11-20",
            "section_id": "section-2",
            "section_title": "Điều 25. Thời gian thử việc",
            "snippet": "Thời gian thử việc do hai bên thỏa thuận",
        }
    ]
    body_res = client.get("/api/legal/search", params={"q": "thử việc", "scope": "body", "limit": 5})
    assert body_res.status_code == 200
    assert body_res.json()["results"][0]["section_id"] == "section-2"

    def missing_body(*args, **kwargs):
        raise routes.BodySearchUnavailable("missing index")

    routes.browser.search_body = missing_body
    body_503 = client.get("/api/legal/search", params={"q": "thử việc", "scope": "body"})
    assert body_503.status_code == 503
    assert body_503.json()["detail"] == "body_search_unavailable"

    def offline(*args, **kwargs):
        raise routes.LegalBrowserBackendError("offline")

    routes.browser.search = offline
    meta_503 = client.get("/api/legal/search", params={"q": "lao"})
    assert meta_503.status_code == 503
    assert meta_503.json()["detail"] == "legal_backend_unavailable"


def test_pin_document_directly_resolves_first_section_and_enforces_owner(monkeypatch):
    from unittest.mock import AsyncMock
    from app.api import workspace_routes
    from app.api.dependencies import verify_csrf
    import app.api.legal_routes as routes

    _client(monkeypatch)
    app = FastAPI()
    app.include_router(routes.router)
    app.dependency_overrides[verify_csrf] = lambda: "ok"
    get_ws = AsyncMock(return_value={"workspace_id": "w-1"})
    monkeypatch.setattr(workspace_routes, "get_workspace", get_ws)
    save = AsyncMock(return_value=True)
    monkeypatch.setattr(workspace_routes, "pin_workspace_evidence", save)
    pin_client = TestClient(app)

    ok_res = pin_client.post(
        "/documents/7/pin",
        data={"workspace_id": "w-1", "note": "Nguồn chính"},
    )
    assert ok_res.status_code == 200
    assert ok_res.json()["status"] == "pinned"
    pinned = save.await_args.args[1]
    assert pinned["document_id"] == 7
    assert pinned["source_kind"] == "legal_evidence"
    assert pinned["excerpt"] == "Điều 25. Thời gian thử việc"
    assert pinned["note"] == "Nguồn chính"

    save.return_value = False
    dup_res = pin_client.post("/documents/7/pin", data={"workspace_id": "w-1"})
    assert dup_res.status_code == 409
    assert dup_res.json()["detail"] == "duplicate_or_workspace_limit"

    assert pin_client.post("/documents/999/pin", data={"workspace_id": "w-1"}).status_code == 404

    get_ws.return_value = None
    assert pin_client.post("/documents/7/pin", data={"workspace_id": "other"}).status_code == 404


def test_search_page_exposes_pin_button_dialog_and_preserves_workspace_id(monkeypatch):
    import re

    client = _client(monkeypatch)
    resp = client.get("/search", params={"q": "lao", "workspace_id": "w-1"})
    assert resp.status_code == 200
    assert resp.headers["cache-control"] == "no-store"
    assert 'data-workspace-id="w-1"' in resp.text
    assert 'data-csrf-token="' in resp.text
    assert 'data-action="pin-search-result"' in resp.text
    assert 'id="search-pin-dialog"' in resp.text
    assert re.search(r"\s(?:style|on[a-z]+)=", resp.text, re.I) is None


def test_legal_document_renders_wrapped_section_text_without_raw_pre(monkeypatch):
    client = _client(monkeypatch)
    response = client.get("/documents/7")
    assert response.status_code == 200
    assert 'class="legal-section-text" data-section-text' in response.text
    assert "<pre>Điều 25." not in response.text
    assert "Chế độ dùng thử:" in response.text or "Demo reviewer:" not in response.text


