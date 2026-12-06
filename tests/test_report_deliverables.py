from unittest.mock import AsyncMock
from io import BytesIO
from zipfile import ZipFile

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from app.api.dependencies import optional_user, verify_csrf


def _analysis():
    return {"analysis_id": "a-1", "kind": "research_report", "status": "ok",
            "result": {"report": {"issue": "Test <script>", "analysis": [{"text": "A claim", "evidence_ids": ["e-1"]}], "exceptions": [], "checklist": [], "unknown": []}},
            "evidence_snapshot": [{"evidence_id": "e-1", "citation": "Article 1", "excerpt": "Snapshot", "source_url": "https://vbpl.vn/test"}]}


@pytest.fixture
def client(monkeypatch):
    from app.api.research_report_routes import router
    app = FastAPI()
    app.dependency_overrides[verify_csrf] = lambda: "ok"
    app.dependency_overrides[optional_user] = lambda: None
    app.include_router(router)
    monkeypatch.setattr("app.api.workspace_routes.get_workspace", AsyncMock(return_value={"analyses": [_analysis()]}))
    return TestClient(app)


def test_exports_are_owner_scoped_no_store_and_preserve_sources(client, monkeypatch):
    md = client.get("/workspaces/w-1/reports/a-1/export?format=md")
    assert md.status_code == 200
    assert "Snapshot" in md.text and "https://vbpl.vn/test" in md.text
    assert md.headers["cache-control"] == "no-store"
    docx = client.get("/workspaces/w-1/reports/a-1/export?format=docx")
    assert docx.status_code == 200
    with ZipFile(BytesIO(docx.content)) as archive:
        assert "Snapshot" in archive.read("word/document.xml").decode()
    monkeypatch.setattr("app.api.workspace_routes.get_workspace", AsyncMock(return_value=None))
    assert client.get("/workspaces/w-1/reports/a-1/export?format=md").status_code == 404


def test_edit_creates_new_unverified_version_and_keeps_snapshot(client, monkeypatch):
    save = AsyncMock(return_value=True)
    monkeypatch.setattr("app.api.research_report_routes.save_workspace_analysis", save)
    response = client.post("/workspaces/w-1/reports/a-1", data={"markdown": "Edited report", "csrf_token": "ok"}, follow_redirects=False)
    assert response.status_code == 303
    stored = save.await_args.args[1]
    assert stored["analysis_id"] != "a-1" and stored["parent_analysis_id"] == "a-1"
    assert stored["status"] == "human_edited_unverified"
    assert stored["evidence_snapshot"] == _analysis()["evidence_snapshot"]
    assert "model_assessment" not in stored


def test_print_view_escapes_user_content_and_unknown_format_is_rejected(client):
    response = client.get("/workspaces/w-1/reports/a-1")
    assert response.status_code == 200
    assert "<script>" not in response.text
    assert client.get("/workspaces/w-1/reports/a-1/export?format=exe").status_code == 422


def test_invalid_evidence_report_is_clearly_unverified_in_editor_and_exports(client, monkeypatch):
    analysis = _analysis()
    analysis.update(status="invalid_structured_response", error_code="invalid_evidence_reference")
    analysis["result"]["report"] = None
    monkeypatch.setattr(
        "app.api.workspace_routes.get_workspace",
        AsyncMock(return_value={"analyses": [analysis]}),
    )

    editor = client.get("/workspaces/w-1/reports/a-1")
    markdown = client.get("/workspaces/w-1/reports/a-1/export?format=md")
    docx = client.get("/workspaces/w-1/reports/a-1/export?format=docx")

    assert editor.status_code == markdown.status_code == docx.status_code == 200
    assert "Bản nháp chưa xác minh" in editor.text
    assert "mã bằng chứng" in editor.text
    assert "Bản nháp chưa xác minh" in markdown.text
    assert "mã bằng chứng" in markdown.text
    with ZipFile(BytesIO(docx.content)) as archive:
        document = archive.read("word/document.xml").decode()
    assert "Bản nháp chưa xác minh" in document
    assert "mã bằng chứng" in document


def test_report_preview_has_source_anchors_and_escapes_active_content():
    from app.services.report_deliverables import report_preview
    analysis = _analysis()
    analysis['markdown'] = '# Memo\n\n- **Check** [e-1]\n\n<script>alert(1)</script>\n[x](javascript:alert(2))'
    html = report_preview(analysis)
    assert '<h1>Memo</h1>' in html
    assert '<strong>Check</strong>' in html
    assert 'href="#report-source-e-1"' in html
    assert '<script>' not in html
    assert 'href="javascript:' not in html
    assert analysis['markdown'].startswith('# Memo')


def test_docx_citations_link_to_snapshots_and_safe_original_url():
    from xml.etree import ElementTree as ET
    from app.services.report_deliverables import report_docx
    analysis = _analysis()
    analysis['markdown'] = 'Known [e-1]; unknown [missing]. [click](javascript:alert(1))'
    analysis['evidence_snapshot'][0]['source_url'] = 'https://vbpl.vn/test?a=1&b=2#article-1'
    with ZipFile(BytesIO(report_docx(analysis))) as archive:
        document = ET.fromstring(archive.read('word/document.xml'))
        relationships = ET.fromstring(archive.read('word/_rels/document.xml.rels'))
    ns = {'w': 'http://schemas.openxmlformats.org/wordprocessingml/2006/main'}
    w = '{' + ns['w'] + '}'
    bookmarks = document.findall('.//w:bookmarkStart', ns)
    assert len(bookmarks) == 1
    links = document.findall('.//w:hyperlink', ns)
    assert any(link.get(w+'anchor') == bookmarks[0].get(w+'name') for link in links)
    assert [r.get('Target') for r in relationships if r.get('Type', '').endswith('/hyperlink')] == ['https://vbpl.vn/test?a=1&b=2#article-1']
    assert all(r.get('TargetMode') == 'External' for r in relationships if r.get('Type', '').endswith('/hyperlink'))
    assert '[missing]' in ''.join(document.itertext())
    assert 'Snapshot' in ''.join(document.itertext())


def test_docx_unsafe_urls_and_duplicate_ids_do_not_create_ambiguous_links():
    from xml.etree import ElementTree as ET
    from app.services.report_deliverables import report_docx
    analysis = _analysis()
    analysis['evidence_snapshot'][0]['source_url'] = 'javascript:alert(1)'
    analysis['evidence_snapshot'].append(dict(analysis['evidence_snapshot'][0], excerpt='Second snapshot'))
    analysis['markdown'] = 'Control\x00 and [e-1]'
    with ZipFile(BytesIO(report_docx(analysis))) as archive:
        document = ET.fromstring(archive.read('word/document.xml'))
        relationships = ET.fromstring(archive.read('word/_rels/document.xml.rels'))
    ns = {'w': 'http://schemas.openxmlformats.org/wordprocessingml/2006/main'}
    assert not [r for r in relationships if r.get('Type', '').endswith('/hyperlink')]
    assert not document.findall('.//w:hyperlink', ns)
    assert 'Second snapshot' in ''.join(document.itertext())


@pytest.mark.parametrize("verdict", ["contradicted", "insufficient"])
def test_old_ok_reports_retain_adverse_assessment_in_editor_and_exports(client, monkeypatch, verdict):
    analysis = _analysis()
    analysis["result"]["model_assessment"] = {"status": "ok", "result": {"claims": [
        {"claim_id": "claim-1", "text": "A claim <script>", "verdict": verdict,
         "quotes": [{"evidence_id": "e-1", "quote": "Snapshot"}]}]}}
    monkeypatch.setattr("app.api.workspace_routes.get_workspace", AsyncMock(return_value={"analyses": [analysis]}))
    editor = client.get("/workspaces/w-1/reports/a-1").text
    markdown = client.get("/workspaces/w-1/reports/a-1/export?format=md").text
    response = client.get("/workspaces/w-1/reports/a-1/export?format=docx")
    with ZipFile(BytesIO(response.content)) as archive:
        from xml.etree import ElementTree as ET
        document_text = "".join(ET.fromstring(archive.read("word/document.xml")).itertext())
    for rendered in (editor, markdown, document_text):
        assert "Bản nháp chưa xác minh" in rendered
        assert verdict in rendered
        assert "claim-1" in rendered
        assert "Snapshot" in rendered
    assert "A claim <script>" not in editor
    assert "Trạng thái: ok" not in markdown
    assert "Trạng thái: ok" not in document_text
@pytest.mark.parametrize('status', ['citation_mismatch', 'provider_error'])
def test_report_adverse_claims_do_not_hide_technical_or_citation_failure(status):
    from app.services.report_deliverables import report_display_status, report_review_notice
    analysis = _analysis()
    analysis['status'] = status
    analysis['result']['model_assessment'] = {'result': {'claims': [{'verdict': 'insufficient'}]}}
    assert report_display_status(analysis) == status
    notice = report_review_notice(analysis)
    assert ('Dẫn nguồn' if status == 'citation_mismatch' else 'Dịch vụ') in notice


def test_report_preview_renders_markdown_tables_and_numeric_citations_safely():
    from app.services.report_deliverables import report_preview

    analysis = _analysis()
    analysis['markdown'] = (
        "## Bảng tổng hợp\n\n"
        "| Hành vi | Mức phạt <script>alert(1)</script> |\n"
        "| --- | --- |\n"
        "| Vượt đèn đỏ | Phạt tiền [1]<br>Tước GPLX<br/>Ghi chú và chưa rõ [9] |\n"
        "| Dòng bị cắt ngang | Phạt"
    )
    html = report_preview(analysis)
    assert '<table class="report-table">' in html
    assert "<th>Mức phạt &lt;script&gt;alert(1)&lt;/script&gt;</th>" in html
    assert '<script>' not in html
    assert 'Phạt tiền <a' in html
    assert '</a><br>Tước GPLX<br>Ghi chú' in html
    assert 'Dòng bị cắt ngang' not in html
    assert 'href="#report-source-e-1"' in html
    assert '[9]' in html
    assert 'href="#report-source-9"' not in html


def test_docx_includes_styles_xml_heading_styles_and_markdown_tables():
    from xml.etree import ElementTree as ET
    from app.services.report_deliverables import report_docx

    analysis = _analysis()
    analysis['markdown'] = (
        "# Bản Ghi Nhớ Nghiên Cứu Pháp Lý\n\n"
        "## 1. Vấn đề pháp lý\n\n"
        "### Tiểu mục đối chiếu\n\n"
        "| Hành vi | Mức phạt |\n"
        "| --- | --- |\n"
        "| Vượt đèn đỏ ô tô | 18-20 triệu [e-1] |"
    )
    with ZipFile(BytesIO(report_docx(analysis))) as archive:
        names = set(archive.namelist())
        assert "word/styles.xml" in names
        styles_xml = ET.fromstring(archive.read("word/styles.xml"))
        content_types = ET.fromstring(archive.read("[Content_Types].xml"))
        rels = ET.fromstring(archive.read("word/_rels/document.xml.rels"))
        document = ET.fromstring(archive.read("word/document.xml"))

    ns = {"w": "http://schemas.openxmlformats.org/wordprocessingml/2006/main"}
    w = "{" + ns["w"] + "}"
    style_ids = {el.get(w + "styleId") for el in styles_xml.findall(".//w:style", ns)}
    assert {"Normal", "Heading1", "Heading2", "Heading3"} <= style_ids
    assert any(
        el.get("PartName") == "/word/styles.xml"
        for el in content_types
    )
    assert any(
        r.get("Target") == "styles.xml" and r.get("Type", "").endswith("/styles")
        for r in rels
    )
    pstyles = {el.get(w + "val") for el in document.findall(".//w:pStyle", ns)}
    assert {"Heading1", "Heading2", "Heading3"} <= pstyles
    tables = document.findall(".//w:tbl", ns)
    assert len(tables) == 1
    assert len(tables[0].findall(".//w:tr", ns)) == 2
    assert "18-20 triệu" in "".join(tables[0].itertext())
