"""Carry bounded user-authored situation for an explicit follow-up.

Callers must supply owner-scoped history. Assistant answers are never facts.
"""
import re
from collections.abc import Mapping, Sequence

from app.services.legal_topic_terms import (
    extract_official_topic_phrases,
    fold_topic_text,
    local_rescue_terms,
)
from app.services.official_search_plan import DOCUMENT_REFERENCE
from app.services.pii import redact_pii

_MAX_FOLLOWUP_CONTEXT_CHARS = 1000
_NON_SUBSTANTIVE_TERMS = frozenset({"xin", "chao", "cam", "alo", "khac", "vui", "long"})
_FOLLOWUP_RE = re.compile(
    r"^(?:vay|the|con|neu vay|vay thi|the thi|the con|con neu|con truong hop|vay neu|con ve)\b"
    r"|\b(?:the neu|hoi tiep|nhu tren|o tren|tinh huong truoc|truoc do|cau hoi truoc"
    r"|vua neu|vua roi|vua noi|o cau tren|trong hoi thoai nay|giai thich them|noi ro hon"
    r"|chi tiet hon|cho vi du|neu truong hop do|voi truong hop do|trong truong hop do)\b"
    r"|\b(?:muc luong(?: cong viec)?|cong viec|tinh huong|hop dong|truong hop|van ban|thoi gian|thoi han"
    r"|quy dinh|dieu khoan|muc phat|hanh vi|phuong tien|vu viec|van de|loi vi pham)\s+(?:do|nay|tren)\b",
    re.UNICODE,
)


def is_explicit_followup(query: str) -> bool:
    folded = fold_topic_text(query)
    if _FOLLOWUP_RE.search(folded):
        return True
    words = folded.split()
    return len(words) <= 14 and bool(re.search(r"\b(?:thi sao|ra sao)\s*[?.!]*$", folded))


def _has_substantive_legal_context(text: str) -> bool:
    if extract_official_topic_phrases(text, limit=4) or DOCUMENT_REFERENCE.search(text):
        return True
    meaningful = [
        term
        for term in local_rescue_terms(text, limit=12)
        if term not in _NON_SUBSTANTIVE_TERMS
    ]
    return len(meaningful) >= 2


def followup_context(query: str, history: Sequence[Mapping]) -> str | None:
    if not is_explicit_followup(query):
        return None
    topics = set(extract_official_topic_phrases(query, limit=8))
    recent = list(history[-8:])

    if topics:
        for message in reversed(recent):
            previous = str(message.get("user_query") or "")[:_MAX_FOLLOWUP_CONTEXT_CHARS]
            if not previous or previous == query:
                continue
            previous_topics = set(extract_official_topic_phrases(previous, limit=8))
            if previous_topics and topics.intersection(previous_topics):
                return redact_pii(previous)
        # Allow an explicit duration back-reference ("thời gian đó" / "thời hạn đó")
        # only when the immediately preceding turn actually frames a time/duration rule.
        if re.search(r"\bthoi\s+(?:gian|han)\s+do\b", fold_topic_text(query)):
            for message in reversed(recent):
                previous = str(message.get("user_query") or "")[:_MAX_FOLLOWUP_CONTEXT_CHARS]
                if not previous or previous == query:
                    continue
                if re.search(r"\b(?:thoi\s+(?:gian|han)|bao\s+lau)\b", fold_topic_text(previous)) and _has_substantive_legal_context(previous):
                    return redact_pii(previous)
                break
        return None

    # With no recognized lexicon topic in the follow-up, start from the immediate
    # prior user turn; if that turn is itself a follow-up, walk back up to 2 turns
    # to include its anchor question while preserving cross-session bounds.
    collected: list[str] = []
    anchor_found = False
    for message in reversed(recent):
        previous = str(message.get("user_query") or "")[:_MAX_FOLLOWUP_CONTEXT_CHARS]
        if not previous or previous == query:
            continue
        collected.append(previous)
        if not is_explicit_followup(previous):
            anchor_found = _has_substantive_legal_context(previous)
            break
        if len(collected) >= 3:
            break

    if not collected:
        return None
    if not anchor_found and not any(_has_substantive_legal_context(item) for item in collected):
        return None

    ordered = [redact_pii(item) for item in reversed(collected)]
    combined = "\n".join(ordered)
    if len(combined) > _MAX_FOLLOWUP_CONTEXT_CHARS:
        # Keep the anchor turn intact plus as much of the latest follow-up as fits.
        if len(ordered) > 1:
            tail = ordered[-1]
            head_budget = max(0, _MAX_FOLLOWUP_CONTEXT_CHARS - len(tail) - 1)
            if head_budget >= 40:
                combined = f"{ordered[0][:head_budget]}\n{tail}"
            else:
                combined = ordered[0][:_MAX_FOLLOWUP_CONTEXT_CHARS]
        else:
            combined = combined[:_MAX_FOLLOWUP_CONTEXT_CHARS]
    return combined
