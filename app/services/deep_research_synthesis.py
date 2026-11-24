"""Single-flow Vietnamese Deep Research synthesis with numbered legal citations."""
from __future__ import annotations

import re
from typing import Any

from app.services.direct_llm import (
    LLMUseCase,
    _strip_reasoning_blocks,
    generate_llm_response_with_metadata,
)

_MAX_SYNTHESIS_SOURCES = 8
_MAX_TOTAL_SOURCE_CHARS = 24_000
_OUTER_MD_FENCE_RE = re.compile(
    r"^\s*```(?:markdown|md)?\s*\r?\n(.*?)\r?\n\s*```\s*$",
    re.DOTALL | re.IGNORECASE,
)


def _date_sort_key(item: dict[str, Any]) -> tuple[int, str]:
    raw = str(item.get("issued_date") or item.get("reported_effective_from") or "").strip()
    if iso := re.search(r"(\d{4})-(\d{2})-(\d{2})", raw):
        return (1, f"{iso.group(1)}-{iso.group(2)}-{iso.group(3)}")
    if dmy := re.search(r"(\d{2})/(\d{2})/(\d{4})", raw):
        return (1, f"{dmy.group(3)}-{dmy.group(2)}-{dmy.group(1)}")
    if yr := re.search(r"\b(19\d{2}|20\d{2})\b", str(item.get("citation") or item.get("title") or "")):
        return (1, f"{yr.group(1)}-01-01")
    return (0, "")


def _build_numbered_sources(
    evidence: list[dict[str, Any]],
    *,
    max_sources: int = _MAX_SYNTHESIS_SOURCES,
    max_total_chars: int = _MAX_TOTAL_SOURCE_CHARS,
) -> tuple[list[dict[str, Any]], str]:
    """Order sources (newer dated instruments first) and format numbered prompt blocks."""
    indexed = list(enumerate(evidence))
    ordered = sorted(
        indexed,
        key=lambda pair: (_date_sort_key(pair[1]), -pair[0]),
        reverse=True,
    )[:max_sources]

    per_source_cap = max(1_200, max_total_chars // max(1, len(ordered)))
    numbered: list[dict[str, Any]] = []
    blocks: list[str] = []
    used_chars = 0

    for idx, (_orig_idx, item) in enumerate(ordered, 1):
        ev_id = str(item.get("evidence_id") or f"src-{idx}")
        citation = str(item.get("citation") or item.get("title") or f"Nguồn {idx}").strip()[:300]
        title = str(item.get("title") or citation).strip()[:300]
        issued = str(item.get("issued_date") or "").strip()
        effective = str(item.get("reported_effective_from") or "").strip()
        url = str(item.get("source_url") or "").strip()
        raw_text = str(item.get("original") or item.get("excerpt") or "").strip()
        budget = min(per_source_cap, max(400, max_total_chars - used_chars))
        excerpt = raw_text[:budget].strip()
        used_chars += len(excerpt)

        meta_parts = [f"mã={ev_id}"]
        if issued:
            meta_parts.append(f"ban hành={issued}")
        if effective:
            meta_parts.append(f"hiệu lực nguồn ghi={effective}")
        if url:
            meta_parts.append(f"nguồn={url}")
        header = f"[{idx}] {citation} ({' · '.join(meta_parts)})"
        blocks.append(f"{header}\n{excerpt}")

        numbered.append(
            {
                "index": idx,
                "evidence_id": ev_id,
                "citation": citation,
                "title": title,
                "issued_date": issued or None,
                "source_url": url,
                "retrieved_at": item.get("retrieved_at"),
                "excerpt": excerpt,
            }
        )

    return numbered, "\n\n---\n\n".join(blocks)


def _clean_markdown_output(raw: str) -> str:
    cleaned = _strip_reasoning_blocks(raw or "").strip()
    if match := _OUTER_MD_FENCE_RE.match(cleaned):
        cleaned = match.group(1).strip()
    lines = cleaned.splitlines()
    while lines and not lines[-1].strip():
        lines.pop()
    if lines and lines[-1].lstrip().startswith("|") and not lines[-1].rstrip().endswith("|"):
        lines.pop()
    return "\n".join(lines).strip()


async def synthesize_deep_research_report(
    question: str,
    evidence: list[dict[str, Any]],
    *,
    follow_up: str | None = None,
) -> dict[str, Any]:
    """Synthesize a clean Markdown Vietnamese legal research report grounded in numbered sources."""
    clean_question = " ".join(str(question or "").split()).strip()[:2_000]
    if not clean_question or not evidence:
        raise ValueError("invalid_synthesis_request")

    numbered, sources_block = _build_numbered_sources(evidence)
    clean_followup = " ".join(str(follow_up or "").split()).strip()[:2_000]

    prompt_parts = [f"Vấn đề nghiên cứu chính:\n{clean_question}"]
    if clean_followup:
        prompt_parts.append(f"Câu hỏi / yêu cầu phân tích tiếp theo:\n{clean_followup}")
    prompt_parts.append(
        "Danh sách nguồn căn cứ được đánh số (dữ liệu tham chiếu, KHÔNG tự bịa nguồn ngoài danh sách này):\n\n"
        + sources_block
    )
    prompt = "\n\n".join(prompt_parts)

    system_prompt = (
        "Bạn là chuyên gia nghiên cứu pháp luật Việt Nam của VietLex. "
        "Hãy tổng hợp một Báo cáo Nghiên cứu Pháp lý trình bày bằng Markdown rõ ràng, mạch lạc "
        "CHỈ dựa trên các nguồn căn cứ được đánh số [1], [2]... dưới đây.\n\n"
        "Cấu trúc bắt buộc:\n"
        "## Tóm tắt kết luận\n"
        "(Trả lời trực diện câu hỏi nghiên cứu hoặc câu hỏi tiếp theo trong 3–5 câu ngắn gọn kèm [1], [2])\n\n"
        "## Phân tích chi tiết & Căn cứ pháp lý\n"
        "(Phân tích theo nhóm vấn đề/điều kiện/chế tài; KHUYẾN KHÍCH dùng bảng Markdown "
        "`| Nhóm hành vi / Nội dung | Quy định / Mức xử phạt | Căn cứ |` nếu dữ liệu có nhiều mục hoặc mức phạt; "
        "mỗi nhận định gắn [1], [2] tương ứng đúng số thứ tự nguồn)\n\n"
        "## Lưu ý áp dụng & Hiệu lực văn bản\n"
        "(So sánh thời điểm ban hành nếu có nhiều văn bản như 2024 so với 2019; nêu rõ nếu văn bản mới thay thế/điều chỉnh; "
        "luôn ghi chú tình trạng hiệu lực hiện hành chưa được chứng nhận tự động, cần đối chiếu văn bản gốc)\n\n"
        "## Điểm cần xác minh thêm\n"
        "(Nêu trung thực các phần nguồn chưa đề cập đủ hoặc điều khoản ngoại lệ cần đọc thêm, không suy đoán).\n\n"
        "Quy tắc nghiêm ngặt: Chỉ dùng dấu trích dẫn dạng [1], [2]... nằm trong phạm vi danh sách nguồn được cấp. "
        "Không tạo bất kỳ thẻ HTML nào (kể cả <br>), không in quá trình suy nghĩ, không tự bịa số hiệu văn bản hay mức phạt không có trong nguồn."
    )

    try:
        generation = await generate_llm_response_with_metadata(
            prompt,
            system_prompt,
            max_output_tokens=6_144,
            use_case=LLMUseCase.ANSWER,
        )
    except Exception:
        return {
            "status": "provider_error",
            "markdown": "",
            "sources": numbered,
            "cited_indices": [],
            "provider": "unobserved",
            "model": "unobserved",
            "provider_status": "exception",
        }

    if getattr(generation, "status", None) != "success":
        return {
            "status": "provider_error",
            "markdown": "",
            "sources": numbered,
            "cited_indices": [],
            "provider": getattr(generation, "observed_provider", "unobserved"),
            "model": getattr(generation, "observed_model", "unobserved"),
            "provider_status": getattr(generation, "status", "error"),
        }

    markdown = _clean_markdown_output(getattr(generation, "text", "") or "")
    if not markdown:
        return {
            "status": "provider_error",
            "markdown": "",
            "sources": numbered,
            "cited_indices": [],
            "provider": getattr(generation, "observed_provider", "unobserved"),
            "model": getattr(generation, "observed_model", "unobserved"),
            "provider_status": "empty_response",
        }

    max_index = len(numbered)
    cited_indices = sorted(
        {int(match) for match in re.findall(r"\[(\d+)\]", markdown) if 1 <= int(match) <= max_index}
    )
    return {
        "status": "ok",
        "markdown": markdown,
        "sources": numbered,
        "cited_indices": cited_indices,
        "provider": getattr(generation, "observed_provider", "unobserved"),
        "model": getattr(generation, "observed_model", "unobserved"),
        "provider_status": generation.status,
    }
