from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def test_favicon_uses_the_local_svg_asset() -> None:
    from fastapi.testclient import TestClient

    from app.main import app

    response = TestClient(app).get("/favicon.ico")

    assert response.status_code == 200
    assert response.history
    assert response.history[0].status_code == 307
    assert response.url.path == "/static/favicon.svg"
    assert response.headers["content-type"].startswith("image/svg+xml")


def test_index_reuses_existing_csrf_cookie() -> None:
    from fastapi.testclient import TestClient
    from app.main import app

    client = TestClient(app)
    token = "a" * 64
    client.cookies.set("csrf_token", token)
    response = client.get("/")

    assert response.status_code == 200
    assert response.headers["cache-control"] == "no-store"
    assert response.cookies.get("csrf_token") == token
    assert f'name="csrf_token" value="{token}"' in response.text


def test_index_uses_local_assets_and_exposes_accessible_controls() -> None:
    html = (ROOT / "app/templates/index.html").read_text(encoding="utf-8")

    assert "https://cdn.tailwindcss.com" not in html
    assert "https://unpkg.com" not in html
    assert "https://cdn.jsdelivr.net" not in html
    assert "fonts.googleapis.com" not in html
    assert 'href="/static/css/vietlex.css"' in html
    assert 'src="/static/js/vietlex.js"' in html
    assert 'aria-label="Tìm hội thoại"' in html
    assert 'name="nemo_enabled"' not in html
    assert 'id="system-readiness"' in html
    assert 'id="theme-toggle"' in html
    assert 'href="/workspaces"' in html
    assert 'href="/evaluation-lab"' in html


def test_message_template_has_visible_actions_and_honest_source_copy() -> None:
    html = (ROOT / "app/templates/chat_message.html").read_text(encoding="utf-8")

    assert "Tài liệu tham chiếu (Qdrant)" not in html
    assert "Nguồn pháp lý truy xuất" in html
    assert 'data-action="copy-answer"' in html
    assert 'data-action="retry"' in html
    assert 'data-action="evaluate"' in html
    assert 'name="csrf_token"' in html
    assert "evidence_views" in html
    assert 'href="{{ evidence.source_url }}"' in html
    assert 'href="/documents/{{ evidence.document_id }}"' in html
    assert 'data-action="pin-evidence"' in html
    assert 'data-action="inspect-retrieval"' in html
    assert "Liên kết bằng chứng" in html


def test_history_template_and_registry_summary_match_live_card_structure() -> None:
    history_html = (ROOT / "app/templates/chat_history_messages.html").read_text(encoding="utf-8")
    summary_tpl = (ROOT / "app/templates/legal_registry_summary.html").read_text(encoding="utf-8")

    assert 'class="claim-evidence-link"' in history_html
    assert 'data-action="toggle-tech-details"' in history_html
    assert 'class="tech-details-bar"' in history_html
    assert "if registry_number and registry_number.strip()" in summary_tpl



def test_external_official_evidence_is_labeled_in_current_and_saved_chat() -> None:
    from jinja2 import Environment, FileSystemLoader, select_autoescape
    from types import SimpleNamespace
    from app.services.evidence_presenter import (
        TrustedOfficialEvidenceContext,
        present_context,
    )

    context = (
        "[Nguồn chính thức ngoài VietLex · 45/2019/QH14]\n"
        "Nguồn: https://vanban.chinhphu.vn/default.aspx?docid=123\n"
        "Nguồn loại: official_external\n"
        "Hiệu lực pháp lý: unverified\n"
        "SHA-256 nguồn: " + "a" * 64 + "\n"
        "Thời điểm đọc: 2026-10-15T10:00:00+00:00\n"
        "Phương thức đọc: visible_html_text\n"
        "Tiêu đề: Bộ luật Lao động\n"
        "Mức lương thử việc ít nhất bằng 85%."
    )
    view = present_context(TrustedOfficialEvidenceContext(context))
    env = Environment(
        loader=FileSystemLoader(ROOT / "app/templates"),
        autoescape=select_autoescape(),
    )
    current = env.get_template("chat_message.html").render(
        user_msg="Câu hỏi",
        bot_msg="Câu trả lời",
        trace_id="trace-1",
        evidence_views=[view],
        claim_support=[],
        request=SimpleNamespace(cookies={}),
    )
    history = env.get_template("chat_history_messages.html").render(
        messages=[
            SimpleNamespace(
                user_query="Câu hỏi",
                bot_response="Câu trả lời",
                trace_id="trace-1",
                evidence_views=[view],
                claim_support=[],
                cached=False,
                feedback=None,
            )
        ],
        request=SimpleNamespace(cookies={}),
    )

    for html in (current, history):
        assert "Nguồn chính thức ngoài VietLex" in html
        assert "Hiệu lực chưa xác minh" in html
        assert "https://vanban.chinhphu.vn/default.aspx?docid=123" in html
        assert "2026-10-15T10:00:00+00:00" in html
        assert "SHA-256 nguồn: " + "a" * 64 in html
        assert "SHA-256 tệp PDF" not in html
        assert "a" * 64 in html


def test_pdf_provenance_is_rendered_in_current_and_saved_chat() -> None:
    from jinja2 import Environment, FileSystemLoader, select_autoescape
    from types import SimpleNamespace
    from app.services.evidence_presenter import (
        TrustedOfficialEvidenceContext,
        present_context,
    )

    context = (
        "[Nguồn chính thức ngoài VietLex · 12/2025/QH14]\n"
        "Nguồn: https://congbao.chinhphu.vn/van-ban/law.htm\n"
        "Nguồn loại: official_external\n"
        "Hiệu lực pháp lý: unverified\n"
        "SHA-256 nội dung trích xuất: " + "a" * 64 + "\n"
        "SHA-256 tệp PDF: " + "b" * 64 + "\n"
        "Tệp PDF: https://datafiles.chinhphu.vn/law.pdf\n"
        "Phạm vi trang PDF: 1-5/12\n"
        "Đọc một phần PDF: có\n"
        "Thời điểm đọc: 2026-10-15T10:00:00+00:00\n"
        "Phương thức đọc: pdf_text\n"
        "Tiêu đề: <img src=x onerror=alert(1)>\n"
        "Quy định về nhập khẩu phế liệu."
    )
    view = present_context(TrustedOfficialEvidenceContext(context))
    env = Environment(
        loader=FileSystemLoader(ROOT / "app/templates"),
        autoescape=select_autoescape(),
    )
    current = env.get_template("chat_message.html").render(
        user_msg="Câu hỏi",
        bot_msg="Câu trả lời",
        trace_id="trace-pdf",
        evidence_views=[view],
        claim_support=[],
        request=SimpleNamespace(cookies={}),
    )
    history = env.get_template("chat_history_messages.html").render(
        messages=[
            SimpleNamespace(
                user_query="Câu hỏi",
                bot_response="Câu trả lời",
                trace_id="trace-pdf",
                evidence_views=[view],
                claim_support=[],
                cached=False,
                feedback=None,
            )
        ],
        request=SimpleNamespace(cookies={}),
    )

    for html in (current, history):
        assert "SHA-256 nội dung trích xuất: " + "a" * 64 in html
        assert "SHA-256 tệp PDF: " + "b" * 64 in html
        assert 'href="https://congbao.chinhphu.vn/van-ban/law.htm"' in html
        assert 'href="https://datafiles.chinhphu.vn/law.pdf"' in html
        assert "Phạm vi trang PDF: 1-5/12" in html
        assert "Đọc một phần PDF: có" in html
        assert "<img src=x onerror=alert(1)>" not in html
        assert "&lt;img src=x onerror=alert(1)&gt;" in html


def test_missing_evidence_has_explicit_online_handoff():
    from jinja2 import Environment, FileSystemLoader, select_autoescape
    from types import SimpleNamespace
    env=Environment(loader=FileSystemLoader(ROOT/'app/templates'),autoescape=select_autoescape())
    html=env.get_template('chat_message.html').render(user_msg='Câu hỏi & phạm vi?',bot_msg='Chưa đủ nguồn',trace_id='t',evidence_views=[],claim_support=[],request=SimpleNamespace(cookies={}))
    assert '/workspaces?question=' in html
    assert 'Tìm nguồn chính thức trong hồ sơ' in html


def test_claim_support_lists_linked_claims_and_collapses_unlinked_ones() -> None:
    from jinja2 import Environment, FileSystemLoader, select_autoescape
    from types import SimpleNamespace

    env = Environment(loader=FileSystemLoader(ROOT / "app/templates"), autoescape=select_autoescape())
    claims = [
        {"claim_id": "claim-1", "text": "Nhận định có căn cứ.",
         "support_state": "directly_supported", "evidence_indices": [0]},
        {"claim_id": "claim-2", "text": "Nhận định chưa có neo.",
         "support_state": "unresolved", "evidence_indices": []},
    ]

    html = env.get_template("chat_message.html").render(
        user_msg="Câu hỏi", bot_msg="Trả lời", trace_id="trace-1", session_id="s",
        evidence_views=[], claim_support=claims, request=SimpleNamespace(cookies={}),
    )

    assert html.count("<details") == 1
    assert html.index("Nhận định có căn cứ.") < html.index("<details")
    assert html.index("Nhận định chưa có neo.") > html.index("<details")
    assert "Chưa xác định liên kết bằng chứng" in html

    history = env.get_template("chat_history_messages.html").render(
        messages=[{"user_query": "Câu hỏi", "bot_response": "Trả lời", "trace_id": "trace-1",
                   "evidence_views": [], "claim_support": claims, "feedback": None, "cached": False}],
        session_id="s", request=SimpleNamespace(cookies={}),
    )

    assert history.count("<details") == 1
    assert history.index("Nhận định có căn cứ.") < history.index("<details")
    assert history.index("Nhận định chưa có neo.") > history.index("<details")


def test_claim_support_truncates_long_claim_text_in_the_panel() -> None:
    from jinja2 import Environment, FileSystemLoader, select_autoescape
    from types import SimpleNamespace

    env = Environment(loader=FileSystemLoader(ROOT / "app/templates"), autoescape=select_autoescape())
    long_claim = ("Nhận định dài để kiểm tra việc rút gọn trong bảng liên kết. " * 8).strip()
    claims = [{"claim_id": "claim-1", "text": long_claim,
               "support_state": "partially_supported", "evidence_indices": [0]}]

    html = env.get_template("chat_message.html").render(
        user_msg="Câu hỏi", bot_msg="Trả lời", trace_id="trace-1", session_id="s",
        evidence_views=[], claim_support=claims, request=SimpleNamespace(cookies={}),
    )
    history = env.get_template("chat_history_messages.html").render(
        messages=[{"user_query": "Câu hỏi", "bot_response": "Trả lời", "trace_id": "trace-1",
                   "evidence_views": [], "claim_support": claims, "feedback": None, "cached": False}],
        session_id="s", request=SimpleNamespace(cookies={}),
    )

    for page in (html, history):
        assert "…" in page
        assert long_claim not in page


def test_local_css_covers_focus_touch_and_reduced_motion() -> None:
    css = "\n".join(
        path.read_text(encoding="utf-8")
        for path in (
            ROOT / "app/static/css/vietlex.css",
            ROOT / "app/static/css/vietlex-enhancements.css",
        )
    )

    assert ":focus-visible" in css
    assert "@media (prefers-reduced-motion: reduce)" in css
    assert "@media (max-width:" in css and "760px" in css
    assert "--color-accent" in css


def test_evaluation_ui_names_code_metrics_and_handles_ragas_na() -> None:
    script = (ROOT / "app/static/js/vietlex.js").read_text(encoding="utf-8")

    assert "Kiểm tra tự động của lượt trả lời" in script
    assert "Không có điểm Ragas" in script
    assert "reason_not_applicable" in script
    assert "timings" in script


def test_markdown_and_typography_support_legal_answer_structure() -> None:
    script = (ROOT / "app/static/js/vietlex.js").read_text(encoding="utf-8")
    css = (ROOT / "app/static/css/vietlex-enhancements.css").read_text(
        encoding="utf-8"
    )

    assert "renderInlineMarkdown" in script
    assert "ordered-list" in script
    assert ".answer-text h3" in css
    assert ".answer-text ol" in css
    assert ".streaming-cursor" in css


def test_chat_ui_exposes_live_pipeline_progress() -> None:
    html = (ROOT / "app/templates/index.html").read_text(encoding="utf-8")
    script = (ROOT / "app/static/js/vietlex.js").read_text(encoding="utf-8")

    assert 'id="pipeline-progress"' in html
    assert "/api/progress/" in script
    assert "request_id" in script


def test_legal_search_uses_compact_page_specific_typography() -> None:
    html = (ROOT / "app/templates/legal_search.html").read_text(encoding="utf-8")
    css = (ROOT / "app/static/css/vietlex-enhancements.css").read_text(
        encoding="utf-8"
    )

    assert 'class="legal-page legal-search-page"' in html
    assert ".legal-search-page>.welcome-card" in css
    assert ".legal-results h2" in css
    assert "font-size:clamp(1.1rem" in css


def test_workspace_and_evaluation_lab_templates_expose_real_workflows() -> None:
    workspace = (ROOT / "app/templates/research_workspace.html").read_text(encoding="utf-8")
    lab = (ROOT / "app/templates/evaluation_lab.html").read_text(encoding="utf-8")
    document = (ROOT / "app/templates/legal_document.html").read_text(encoding="utf-8")
    script = (ROOT / "app/static/js/research-workspace.js").read_text(encoding="utf-8")

    assert "Phạm vi bằng chứng" in workspace
    assert "/analyses/selected" in workspace
    assert "/analyses/compare" in workspace
    assert "/analyses/obligations" in workspace
    assert "/research/plan" in workspace
    assert "official_research_enabled" in workspace
    assert "Mở trang này không chạy đánh giá mới." in lab
    assert "Git dirty" in lab
    assert "Trợ lý nghiên cứu" in document
    assert "evidenceGroup" in script
    assert "change_type" in script
    assert "modality" in script
    assert "source.snippet" in script
    assert "data-research-plan" in script
    assert 'enctype="multipart/form-data"' in workspace
    assert "workspace.documents" in workspace
    assert "data-document-clause" in workspace
    assert "data-contract-review" in workspace
    assert "contract_review" in script
    assert "legal_evidence_ids" in script


def test_product_forms_and_navigation_are_usable_without_chat_script() -> None:
    nav = (ROOT / "app/templates/product_nav.html").read_text(encoding="utf-8")
    admin = (ROOT / "app/templates/admin.html").read_text(encoding="utf-8")
    workspace = (ROOT / "app/templates/research_workspace.html").read_text(encoding="utf-8")
    assert 'href="/account"' in nav
    assert "filter_action|default('/admin')" in (ROOT / "app/templates/admin_filters.html").read_text(encoding="utf-8")
    accounts = (ROOT / "app/templates/admin_users_page.html").read_text(encoding="utf-8")
    assert 'method="get" action="/admin/users"' in accounts
    assert "extends 'admin_base.html'" in admin
    assert "/static/js/vietlex.js" not in admin
    assert 'type="hidden" name="evidence_a"' in workspace
    assert 'include "product_nav.html"' in workspace


def test_admin_detail_separates_external_http_calls_from_llm_tokens() -> None:
    html = (ROOT / "app/templates/admin_details.html").read_text(encoding="utf-8")
    usage = (ROOT / "app/templates/admin_usage.html").read_text(encoding="utf-8")

    assert "Các lần gọi dịch vụ ngoài không dùng token LLM" in html
    assert "external_calls" in html
    assert "HTTP request" in html
    assert "Official web / metadata kết quả" in html
    assert "Rà soát tài liệu người dùng" in html
    assert "Provider / model tạo câu trả lời" not in usage
