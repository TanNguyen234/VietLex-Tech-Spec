from __future__ import annotations

from collections.abc import Mapping
from datetime import date
from threading import Lock
from typing import Any

from app.evaluation.legal_citations import parse_legal_citations


_CODE_LIMITATION = (
    "Kiểm tra tự động không thay thế ý kiến luật sư hoặc xác nhận hiệu lực hiện hành của văn bản."
)
_STRUCTURED_MODES = frozenset({
    "bounded_full_document_review", "selected_evidence_research_report",
    "retained_source_analysis", "selected_evidence_claim_verification",
    "selected_evidence_model_comparison", "human_admin_reviewed_legal_effect",
    "user_document_review", "official_web",
})

_TIMING_LABELS = {
    "t_guardrails_input": "Kiểm tra an toàn câu hỏi",
    "t_cache": "Tra cứu kết quả đã lưu",
    "t_rewrite": "Chuẩn hóa câu hỏi",
    "t_retrieval": "Tìm kiếm văn bản luật",
    "t_hybrid": "Tìm kiếm theo ngữ nghĩa",
    "t_lexical": "Tìm kiếm theo từ khóa",
    "t_candidate": "Tổng hợp kết quả tìm kiếm",
    "t_resolve_chunk": "Trích xuất điều khoản liên quan",
    "t_rerank": "Sắp xếp mức độ phù hợp",
    "t_llm": "Tổng hợp câu trả lời",
    "t_guardrails_output": "Kiểm tra an toàn câu trả lời",
    "t_total": "Tổng thời gian",
}


class DailyRagasQuota:
    def __init__(self, *, client_limit: int, global_limit: int) -> None:
        self._client_limit = client_limit
        self._global_limit = global_limit
        self._day: date | None = None
        self._global_count = 0
        self._client_counts: dict[str, int] = {}
        self._lock = Lock()

    def reserve(self, client_id: str, *, today: date | None = None) -> bool:
        current_day = today or date.today()
        with self._lock:
            if self._day != current_day:
                self._day = current_day
                self._global_count = 0
                self._client_counts.clear()
            client_count = self._client_counts.get(client_id, 0)
            if client_count >= self._client_limit:
                return False
            if self._global_count >= self._global_limit:
                return False
            self._client_counts[client_id] = client_count + 1
            self._global_count += 1
            return True


def build_code_evaluation(interaction: Mapping[str, Any]) -> dict[str, Any]:
    metrics = interaction.get("metrics")
    metrics = metrics if isinstance(metrics, Mapping) else {}
    latency = metrics.get("latency")
    latency = latency if isinstance(latency, Mapping) else {}
    response = str(interaction.get("bot_response") or "")
    contexts = interaction.get("contexts")
    context_count = len(contexts) if isinstance(contexts, list) else 0
    observed_context_count = int(metrics.get("context_count", context_count) or 0)
    parsed_citation_count = len(parse_legal_citations(response))
    request_status = str(metrics.get("request_status") or "unobserved")
    technical_error = metrics.get("technical_error") is not None
    retrieval = interaction.get("retrieval_trace")
    structured = isinstance(retrieval, Mapping) and retrieval.get("mode") in _STRUCTURED_MODES
    timings = [
        {
            "key": key,
            "label": _TIMING_LABELS[key],
            "seconds": round(float(latency[key]), 4),
        }
        for key in _TIMING_LABELS
        if isinstance(latency.get(key), (int, float))
    ]
    return {
        "status": "available",
        "summary": {
            "request_status": request_status,
            "latency_seconds": latency.get("t_total"),
            "cached": bool(interaction.get("cached")),
            "context_count": observed_context_count,
            "citation_count": metrics.get("citation_count", 0),
            "parsed_citation_count": parsed_citation_count,
            "no_evidence": bool(metrics.get("no_evidence")),
            "technical_error": technical_error,
            "observed_provider": metrics.get("observed_provider") or "unobserved",
            "observed_model": metrics.get("observed_model") or "unobserved",
        },
        "checks": [
            {
                "key": "request_completed",
                "label": "Xử lý hoàn tất",
                "status": "pass" if (request_status in {"ok", "cache_hit"} or request_status.endswith("_ok")) and not technical_error else "fail",
                "value": request_status,
                "meaning": "Hệ thống hoàn tất trả lời mà không gặp lỗi kỹ thuật.",
            },
            {
                "key": "context_present",
                "label": "Có nguồn luật tham khảo",
                "status": "N/A" if structured else "pass" if observed_context_count > 0 else "fail",
                "value": "N/A" if structured else observed_context_count,
                "meaning": "Chỉ áp dụng cho lượt hỏi đáp có lưu nguồn." if structured else "Số đoạn văn bản pháp luật được dùng để lập câu trả lời.",
            },
            {
                "key": "citation_present",
                "label": "Có trích dẫn điều luật",
                "status": "N/A" if structured else "pass" if parsed_citation_count > 0 else "fail",
                "value": "N/A" if structured else parsed_citation_count,
                "meaning": "Chỉ áp dụng cho lượt hỏi đáp có lưu câu trả lời." if structured else "Số trích dẫn điều luật được nhận diện trong câu trả lời.",
            },
        ],
        "timings": timings,
        "limitations": [_CODE_LIMITATION] + (["Quy trình nghiên cứu theo hồ sơ lưu kết quả riêng; không áp dụng bộ kiểm tra hỏi đáp nhanh."] if structured else []),
    }


def ragas_metric_catalog(*, has_reference: bool) -> list[dict[str, Any]]:
    return [
        {
            "key": "faithfulness",
            "label": "Mức bám sát nguồn luật",
            "meaning": "Mức độ các nhận định trong câu trả lời được đoạn luật trích xuất hỗ trợ.",
            "applicable": True,
            "limitation": "Điểm cao không chứng minh văn bản còn hiệu lực hoặc kết luận pháp lý tuyệt đối đúng.",
        },
        {
            "key": "answer_relevance",
            "label": "Mức đúng trọng tâm câu hỏi",
            "meaning": "Mức độ câu trả lời giải quyết đúng vấn đề người dùng hỏi.",
            "applicable": True,
            "limitation": "Điểm đánh giá tự động bởi AI chỉ mang tính tham khảo.",
        },
        {
            "key": "answer_accuracy",
            "label": "Độ chính xác so với đáp án mẫu",
            "meaning": "Mức độ câu trả lời khớp với đáp án mẫu đã kiểm chứng.",
            "applicable": has_reference,
            "display_value": None if has_reference else "N/A",
            "reason_not_applicable": "Hỏi đáp trực tiếp chưa có đáp án mẫu để đối chiếu.",
            "limitation": "Cần có đáp án mẫu đã được kiểm chứng.",
        },
        {
            "key": "context_precision",
            "label": "Độ tập trung nguồn luật",
            "meaning": "Mức độ các đoạn luật tìm được tập trung vào đúng vấn đề cần hỏi.",
            "applicable": has_reference,
            "display_value": None if has_reference else "N/A",
            "reason_not_applicable": "Hỏi đáp trực tiếp chưa có bộ nguồn chuẩn để so sánh.",
            "limitation": "Cần bộ nguồn tham chiếu để chấm chính xác.",
        },
        {
            "key": "context_recall",
            "label": "Độ đầy đủ nguồn luật",
            "meaning": "Tỷ lệ căn cứ cần thiết đã được tìm thấy trong các đoạn luật.",
            "applicable": has_reference,
            "display_value": None if has_reference else "N/A",
            "reason_not_applicable": "Hỏi đáp trực tiếp chưa có tập căn cứ chuẩn đầy đủ.",
            "limitation": "Cần tập căn cứ chuẩn đầy đủ.",
        },
    ]
