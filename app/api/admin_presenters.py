"""Pure admin filter, redirect, and audit/interaction formatting helpers."""

from __future__ import annotations

from datetime import date
from urllib.parse import parse_qs, urlencode

from fastapi import HTTPException, Query, Request

from app.services.admin_observability import present_interaction

AUDIT_ACTION_LABELS = {
    "role_admin": "Cấp quyền quản trị",
    "role_user": "Chuyển về người dùng thường",
    "sessions_revoked": "Thu hồi phiên đăng nhập",
    "account_disabled": "Vô hiệu hóa tài khoản",
    "account_active": "Kích hoạt tài khoản",
    "account_provisioned": "Tạo tài khoản hệ thống",
    "request_export": "Xuất CSV lịch sử hỏi đáp",
    "feedback_triaged": "Cập nhật xử lý phản hồi",
}


def sanitize_admin_interaction(log: dict) -> dict:
    return present_interaction(log)


def admin_filters(
    search: str = Query("", max_length=100),
    request_status: str = Query("", max_length=50),
    provider: str = Query("", max_length=100),
    model: str = Query("", max_length=200),
    cache_hit: str = Query("", pattern="^(|true|false)$"),
    ragas_status: str = Query("", max_length=50),
    feedback: str = Query("", pattern="^(|up|down)$"),
    start_date: str = Query("", max_length=10),
    end_date: str = Query("", max_length=10),
    user_id: str = Query("", max_length=100),
    session_id: str = Query("", max_length=100),
):
    try:
        parsed_start = date.fromisoformat(start_date) if start_date else None
        parsed_end = date.fromisoformat(end_date) if end_date else None
    except ValueError:
        raise HTTPException(422, "Ngày phải có định dạng YYYY-MM-DD.") from None
    if parsed_start and parsed_end and parsed_start > parsed_end:
        raise HTTPException(422, "Ngày bắt đầu phải trước hoặc bằng ngày kết thúc.")
    if parsed_end == date.max:
        raise HTTPException(422, "Ngày kết thúc vượt phạm vi hỗ trợ.")
    return dict(
        search_query=search,
        request_status=request_status,
        provider=provider,
        model=model,
        cache_hit=None if not cache_hit else cache_hit == "true",
        ragas_status=ragas_status,
        feedback=feedback,
        start_date=parsed_start,
        end_date=parsed_end,
        user_id=user_id,
        session_id=session_id,
    )


def admin_page_links(request: Request, skip: int, limit: int, size: int) -> dict:
    return {
        "previous_url": (
            str(request.url.include_query_params(skip=max(0, skip - limit), limit=limit))
            if skip
            else None
        ),
        "next_url": (
            str(request.url.include_query_params(skip=skip + limit, limit=limit))
            if size == limit
            else None
        ),
        "export_url": "/admin/export.csv?" + str(request.url.query),
    }


def safe_users_redirect(next_query: str) -> str:
    raw = str(next_query or "").lstrip("?").strip()
    if not raw:
        return "/admin/users"
    parsed = parse_qs(raw, keep_blank_values=False)
    allowed: dict[str, str] = {}
    if parsed.get("search"):
        allowed["search"] = parsed["search"][0][:100]
    if parsed.get("account_status") and parsed["account_status"][0] in {"active", "disabled"}:
        allowed["account_status"] = parsed["account_status"][0]
    if parsed.get("role") and parsed["role"][0] in {"admin", "user"}:
        allowed["role"] = parsed["role"][0]
    return f"/admin/users?{urlencode(allowed)}" if allowed else "/admin/users"


def translate_user_admin_error(error: Exception) -> str:
    raw = str(error)
    if "management command" in raw:
        return "Cần hạ tài khoản quản trị viên về người dùng thường trước khi vô hiệu hóa."
    if "last active administrator" in raw:
        return "Không thể hạ quyền quản trị viên đang hoạt động cuối cùng."
    return raw


def short_id(value: str) -> str:
    clean = str(value or "").strip()
    if len(clean) > 12:
        return f"{clean[:8]}…"
    return clean


def format_audit_timestamp(ts: object) -> str:
    if hasattr(ts, "strftime"):
        return ts.strftime("%d/%m/%Y %H:%M UTC")
    text = str(ts or "").strip()
    if "." in text and len(text) >= 19:
        return text.split(".", 1)[0]
    return text


def format_admin_audit_rows(audit_logs: list[dict]) -> list[dict]:
    formatted: list[dict] = []
    for raw in audit_logs or []:
        if not isinstance(raw, dict):
            continue
        item = dict(raw)
        admin_id = str(item.get("administrator_user_id") or "").strip()
        admin_email = str(item.get("administrator_email") or "").strip()
        if admin_id == "management-cli":
            admin_label = "Hệ thống (CLI)"
        elif admin_email:
            admin_label = admin_email
        else:
            admin_label = short_id(admin_id) or "Không rõ"

        action = str(item.get("action") or "").strip()
        action_label = AUDIT_ACTION_LABELS.get(action, action or "Không rõ")

        target_type = str(item.get("target_type") or "").strip()
        target_id = str(item.get("target_id") or "").strip()
        target_email = str(item.get("target_email") or "").strip()
        meta = item.get("metadata") if isinstance(item.get("metadata"), dict) else {}
        if target_type == "user":
            target_label = f"Tài khoản: {target_email or short_id(target_id)}"
        elif target_type == "evaluation_logs":
            if target_id == "bounded-export":
                rows_cnt = meta.get("rows")
                target_label = (
                    f"Lịch sử hỏi đáp ({rows_cnt} dòng)"
                    if rows_cnt is not None
                    else "Lịch sử hỏi đáp"
                )
            else:
                target_label = f"Lượt hỏi đáp: {short_id(target_id)}"
        elif target_type and target_id:
            target_label = f"{target_type}: {target_id}"
        else:
            target_label = target_id or target_type or "Không rõ"

        item["timestamp_text"] = format_audit_timestamp(item.get("timestamp"))
        item["administrator_label"] = admin_label
        item["action_label"] = action_label
        item["target_label"] = target_label
        formatted.append(item)
    return formatted
