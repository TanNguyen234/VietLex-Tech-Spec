from __future__ import annotations

from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest


def _sample_evidence() -> list[dict]:
    return [
        {
            "evidence_id": "ev-old",
            "citation": "Nghị định 100/2019/NĐ-CP",
            "title": "Nghị định 100/2019/NĐ-CP",
            "issued_date": "2019-12-30",
            "source_url": "https://congbao.chinhphu.vn/nd-100-2019.htm",
            "excerpt": "Phạt tiền đối với hành vi vi phạm quy tắc giao thông đường bộ năm 2019.",
            "original": "Phạt tiền đối với hành vi vi phạm quy tắc giao thông đường bộ năm 2019.",
        },
        {
            "evidence_id": "ev-new",
            "citation": "Nghị định 168/2024/NĐ-CP",
            "title": "Nghị định 168/2024/NĐ-CP",
            "issued_date": "2024-12-26",
            "source_url": "https://congbao.chinhphu.vn/nd-168-2024.htm",
            "excerpt": "Phạt tiền từ 18.000.000 đến 20.000.000 đồng đối với không chấp hành tín hiệu đèn.",
            "original": "Phạt tiền từ 18.000.000 đến 20.000.000 đồng đối với không chấp hành tín hiệu đèn.",
        },
    ]


@pytest.mark.asyncio
async def test_synthesize_deep_research_report_orders_newer_sources_strips_think_and_tracks_citations(
    monkeypatch,
) -> None:
    from app.services.deep_research_synthesis import synthesize_deep_research_report

    captured = {}

    async def fake_generate(prompt: str, system_prompt: str = "", **kwargs):
        captured["prompt"] = prompt
        captured["system_prompt"] = system_prompt
        captured["kwargs"] = kwargs
        return SimpleNamespace(
            status="success",
            text=(
                "<think>internal reasoning that must never leak</think>\n"
                "## Tóm tắt kết luận\n"
                "Mức phạt mới áp dụng theo Nghị định 168/2024/NĐ-CP [1], "
                "thay thế quy định cũ [2] [99].\n\n"
                "| Hành vi | Mức phạt |\n"
                "| --- | --- |\n"
                "| Vượt đèn đỏ | 18–20 triệu đồng [1] |"
            ),
            observed_provider="gemini",
            observed_model="gemini-2.5-flash",
        )

    monkeypatch.setattr(
        "app.services.deep_research_synthesis.generate_llm_response_with_metadata",
        fake_generate,
    )

    result = await synthesize_deep_research_report(
        "Các hành vi vi phạm đường bộ phổ biến",
        _sample_evidence(),
    )

    assert result["status"] == "ok"
    assert "<think>" not in result["markdown"]
    assert "internal reasoning" not in result["markdown"]
    assert "## Tóm tắt kết luận" in result["markdown"]
    assert result["provider"] == "gemini"
    assert result["model"] == "gemini-2.5-flash"
    # Newer source (2024-12-26) is prioritized as [1] ahead of 2019-12-30 as [2]
    assert result["sources"][0]["evidence_id"] == "ev-new"
    assert result["sources"][0]["index"] == 1
    assert result["sources"][1]["evidence_id"] == "ev-old"
    assert result["sources"][1]["index"] == 2
    assert result["cited_indices"] == [1, 2]
    assert "[1] Nghị định 168/2024/NĐ-CP" in captured["prompt"]
    assert "2024-12-26" in captured["prompt"]
    assert captured["kwargs"].get("max_output_tokens", 0) >= 6_000
    assert "<br>" in captured["system_prompt"]


def test_clean_markdown_output_strips_trailing_truncated_pipe_row() -> None:
    from app.services.deep_research_synthesis import _clean_markdown_output

    raw = (
        "```markdown\n"
        "## Tóm tắt\n\n"
        "| Hành vi | Mức phạt |\n"
        "| --- | --- |\n"
        "| Đi sai làn | 4–6 triệu [1] |\n"
        "| Vượt đèn | Phạt\n"
        "```"
    )
    cleaned = _clean_markdown_output(raw)
    assert "| Đi sai làn | 4–6 triệu [1] |" in cleaned
    assert "| Vượt đèn | Phạt" not in cleaned
    assert cleaned.endswith("| Đi sai làn | 4–6 triệu [1] |")


@pytest.mark.asyncio
async def test_synthesize_deep_research_report_handles_followup_and_provider_error(
    monkeypatch,
) -> None:
    from app.services.deep_research_synthesis import synthesize_deep_research_report

    captured = {}

    async def fake_generate(prompt: str, system_prompt: str = "", **kwargs):
        captured["prompt"] = prompt
        return SimpleNamespace(
            status="provider_error",
            text="",
            observed_provider="groq",
            observed_model="llama",
        )

    monkeypatch.setattr(
        "app.services.deep_research_synthesis.generate_llm_response_with_metadata",
        fake_generate,
    )

    failed = await synthesize_deep_research_report(
        "Vi phạm giao thông đường bộ",
        _sample_evidence(),
        follow_up="Nếu đi xe máy vượt đèn đỏ phạt bao nhiêu?",
    )
    assert failed["status"] == "provider_error"
    assert failed["markdown"] == ""
    assert "Nếu đi xe máy vượt đèn đỏ phạt bao nhiêu?" in captured["prompt"]

    monkeypatch.setattr(
        "app.services.deep_research_synthesis.generate_llm_response_with_metadata",
        AsyncMock(side_effect=RuntimeError("boom")),
    )
    crashed = await synthesize_deep_research_report("Vi phạm", _sample_evidence())
    assert crashed["status"] == "provider_error"
