from __future__ import annotations

from html.parser import HTMLParser
from pathlib import Path

from jinja2 import Environment, FileSystemLoader, select_autoescape
import pytest

ROOT = Path(__file__).resolve().parents[1]


class _CspCheckParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.violations: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attr_map = dict(attrs)
        if "style" in attr_map:
            self.violations.append(f"{tag}:style")
        for key in attr_map:
            if key.lower().startswith("on"):
                self.violations.append(f"{tag}:{key}")
        if tag == "script" and not attr_map.get("src"):
            stype = (attr_map.get("type") or "").strip().lower()
            if stype != "application/json":
                self.violations.append("inline-script")


def _render(tpl_name: str, **ctx: object) -> str:
    env = Environment(
        loader=FileSystemLoader(str(ROOT / "app" / "templates")),
        autoescape=select_autoescape(["html", "xml"]),
    )
    return env.get_template(tpl_name).render(**ctx)


def test_homepage_includes_message_reader_modal_and_toast_assets() -> None:
    html = _render(
        "index.html",
        progress_transport="sse",
        local_stateless_mode=False,
        current_user=None,
        csrf_token="csrf-123",
        prefill_question="",
        scoped_document=None,
        can_select_llm_route=False,
        llm_targets=[],
        demo_user=None,
    )
    assert 'id="message-reader-modal"' in html
    assert 'data-action="close-message-reader"' in html
    assert 'data-action="reader-font-up"' in html
    assert 'data-action="reader-copy"' in html
    assert "/static/js/product.js" in html
    assert "/static/js/vietlex.js" in html
    assert "/static/css/vietlex-redesign.css" in html
    parser = _CspCheckParser()
    parser.feed(html)
    assert parser.violations == []


@pytest.mark.parametrize("tpl_name", ["chat_message.html", "chat_history_messages.html"])
def test_chat_message_templates_have_expand_button_and_readable_card(tpl_name: str) -> None:
    content = (ROOT / "app" / "templates" / tpl_name).read_text(encoding="utf-8")
    assert 'data-action="expand-message"' in content
    assert "data-readable-message" in content
    parser = _CspCheckParser()
    parser.feed(content)
    assert parser.violations == []


def test_frontend_js_and_css_support_vietlex_ui_and_message_reader() -> None:
    product_js = (ROOT / "app" / "static" / "js" / "product.js").read_text(encoding="utf-8")
    vietlex_js = (ROOT / "app" / "static" / "js" / "vietlex.js").read_text(encoding="utf-8")
    rw_js = (ROOT / "app" / "static" / "js" / "research-workspace.js").read_text(encoding="utf-8")
    redesign_css = (ROOT / "app" / "static" / "css" / "vietlex-redesign.css").read_text(encoding="utf-8")

    assert "VietLexUI" in product_js
    assert "openMessageReader" in vietlex_js
    assert "VietLexUI" in rw_js
    assert "confirm(" not in rw_js.replace("VietLexUI.confirm(", "")
    assert ".vl-toast-stack" in redesign_css
    assert ".vl-dialog-backdrop" in redesign_css
    assert ".vl-reader-modal" in redesign_css
    assert ".vl-dialog .vl-dialog-actions .vl-button-danger" in redesign_css


def test_static_assets_use_no_cache_while_html_uses_no_store() -> None:
    from fastapi.testclient import TestClient

    from app.main import app

    client = TestClient(app)
    for asset_path in (
        "/static/js/product.js",
        "/static/js/vietlex.js",
        "/static/css/vietlex-redesign.css",
    ):
        resp = client.get(asset_path)
        assert resp.status_code == 200
        assert resp.headers.get("cache-control") == "no-cache"

    home = client.get("/")
    assert home.status_code == 200
    assert home.headers.get("cache-control") == "no-store"
