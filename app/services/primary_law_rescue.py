"""Bounded metadata lookup for curated primary-law titles in the selected corpus."""

from __future__ import annotations

import asyncio
import hashlib
import re
import time
from collections import Counter, OrderedDict
from dataclasses import replace
from datetime import date, datetime, timezone
from pathlib import Path
from threading import Lock
from types import SimpleNamespace
from typing import Any

from app.ingestion.legal_text import EvidenceChunk, chunk_document
from app.services.source_quality import assess_source_quality
from app.services.legal_topic_terms import (
    contains_topic_phrase,
    extract_official_topic_phrases,
    fold_topic_text,
    local_rescue_terms,
    matches_legal_situation,
    normalize_colloquial_query,
)


from app.services.primary_law_catalog import (
    _ANTT_DECREE as _ANTT_DECREE,
    _CIVIL as _CIVIL,
    _CIVIL_GENERAL as _CIVIL_GENERAL,
    _CIVIL_PROC as _CIVIL_PROC,
    _CIVIL_STATUS as _CIVIL_STATUS,
    _CONSUMER as _CONSUMER,
    _CRIMINAL as _CRIMINAL,
    _CRIMINAL_PROC as _CRIMINAL_PROC,
    _CYBER_AMEND as _CYBER_AMEND,
    _CYBER_DECREE as _CYBER_DECREE,
    _DOCUMENT_ID as _DOCUMENT_ID,
    _DOMESTIC_VIOLENCE as _DOMESTIC_VIOLENCE,
    _ENTERPRISE as _ENTERPRISE,
    _E_TRANSACTION as _E_TRANSACTION,
    _HOUSEHOLD_TAX_2026 as _HOUSEHOLD_TAX_2026,
    _ID_DECREE as _ID_DECREE,
    _ID_LAW as _ID_LAW,
    _LABOR as _LABOR,
    _LABOR_PENALTY as _LABOR_PENALTY,
    _LAND as _LAND,
    _MARRIAGE as _MARRIAGE,
    _PIT_2025 as _PIT_2025,
    _PIT_RELIEF_2025 as _PIT_RELIEF_2025,
    _PRICE as _PRICE,
    _SOCIAL_INSURANCE as _SOCIAL_INSURANCE,
    _TRAFFIC_DECREE as _TRAFFIC_DECREE,
    _TRAFFIC_LAW as _TRAFFIC_LAW,
    PrimaryLawRescueResult as PrimaryLawRescueResult,
    _LawTitle as _LawTitle,
    _active_turn_text as _active_turn_text,
    _is_explicitly_scoped as _is_explicitly_scoped,
    _number_key as _number_key,
    _planned_titles as _planned_titles,
)


_MAX_TITLE_CANDIDATES = 10
_MAX_DOCUMENT_LOADS = 2
_MAX_EVIDENCE = 3
_MAX_CONTEXT_TOKENS = 720
_PRIMARY_RESCUE_TIMEOUT_SECONDS = 8.0
_ARTICLE_REFERENCE = re.compile(r"\bdieu\s+(\d+)(?:\s*[-–]\s*(\d+))?")
_TOKEN = re.compile(r"[a-z0-9]+")
_PREPARED_DOCUMENT_LOCK = Lock()
_PREPARED_DOCUMENT_CACHE: OrderedDict[
    tuple[Any, ...],
    tuple[dict[tuple[Any, ...], int], tuple[tuple[EvidenceChunk, str, frozenset[str]], ...]],
] = OrderedDict()
_PREPARED_DOCUMENT_CACHE_MAX = 32


def _prepared_chunks_for_document(
    *,
    document_id: int,
    actual_digest: str,
    metadata: Any,
    content: str,
    preserve_unit_max_tokens: int,
    preserve_article_max_tokens: int | None,
    require_preamble: bool,
    chunk_max: int,
    overlap: int,
) -> tuple[dict[tuple[Any, ...], int], tuple[tuple[EvidenceChunk, str, frozenset[str]], ...]]:
    key = (
        document_id,
        actual_digest,
        preserve_unit_max_tokens,
        preserve_article_max_tokens,
        require_preamble,
        chunk_max,
        overlap,
    )
    with _PREPARED_DOCUMENT_LOCK:
        cached = _PREPARED_DOCUMENT_CACHE.get(key)
        if cached is not None:
            _PREPARED_DOCUMENT_CACHE.move_to_end(key)
            return cached

    raw_chunks = chunk_document(
        metadata,
        content,
        preserve_unit_max_tokens=preserve_unit_max_tokens,
        preserve_article_max_tokens=preserve_article_max_tokens,
        require_preamble=require_preamble,
        max_tokens=chunk_max,
        overlap_tokens=overlap,
    )
    group_counts = dict(Counter((chunk.article, chunk.clause) for chunk in raw_chunks))
    prepared = tuple(
        (chunk, folded := fold_topic_text(chunk.text), frozenset(_TOKEN.findall(folded)))
        for chunk in raw_chunks
    )
    entry = (group_counts, prepared)
    with _PREPARED_DOCUMENT_LOCK:
        _PREPARED_DOCUMENT_CACHE[key] = entry
        _PREPARED_DOCUMENT_CACHE.move_to_end(key)
        while len(_PREPARED_DOCUMENT_CACHE) > _PREPARED_DOCUMENT_CACHE_MAX:
            _PREPARED_DOCUMENT_CACHE.popitem(last=False)
    return entry


def _heading_phrase_overlap(query: str, text: str) -> int:
    """Favor a clause heading that names the action in the question."""
    folded_query = re.sub(
        r"\bhet(?=\s+thoi gian thu viec\b)",
        "ket thuc",
        fold_topic_text(query),
    )
    query_tokens = _TOKEN.findall(folded_query)
    heading_tokens = _TOKEN.findall(fold_topic_text(text))[:18]
    heading = " " + " ".join(heading_tokens) + " "
    for size in range(min(6, len(query_tokens)), 1, -1):
        if any(
            " " + " ".join(query_tokens[start : start + size]) + " " in heading
            for start in range(len(query_tokens) - size + 1)
        ):
            return size
    return 0


def _is_keyword_only_clause(text: str) -> bool:
    """Identify a bare list entry without a usable condition or rule."""
    payload = re.split(r"\b\d+\.\s*", text)[-1]
    return len(payload.split()) <= 3


def _trial_facets(query: str) -> tuple[str, ...]:
    """Allocate the bounded evidence slots to issues actually asked about."""
    if not contains_topic_phrase(query, "thử việc"):
        return ()
    folded = fold_topic_text(query)
    facets = []
    if re.search(r"\b(?:thoi gian|thoi han|bao lau|ngay|thang)\b", folded):
        facets.append("trial_duration")
    if re.search(r"\bluong\b", folded):
        facets.append("trial_wage")
    if re.search(r"\b(?:nghi|huy|cham dut|bao truoc)\b", folded):
        facets.append("trial_termination")
    return tuple(facets)


def _contains_topic_phrase(text: str, topic: str) -> bool:
    return contains_topic_phrase(text, topic)


def _field(value: Any, name: str, default: Any = None) -> Any:
    return value.get(name, default) if isinstance(value, dict) else getattr(value, name, default)


def _issuance_date(value: Any) -> date | None:
    if not isinstance(value, str):
        return None
    try:
        parsed = date.fromisoformat(value)
    except ValueError:
        return None
    return parsed if parsed.isoformat() == value else None


def _rescue_browser(settings: Any, browser: Any | None) -> Any:
    if browser is not None:
        return browser
    from app.services.legal_browser import (
        ContentStore,
        LegalBrowser,
        LegalFtsIndex,
        local_legal_index_ready,
    )

    if not getattr(settings, "SERVERLESS_ONLINE_ONLY", False):
        full_content = getattr(settings, "CONTENT_STORE_PATH", None)
        full_fts = getattr(settings, "LEGAL_FTS_PATH", None)
        if (
            full_content is not None
            and full_fts is not None
            and local_legal_index_ready(settings, full_content, full_fts)
        ):
            store = ContentStore(full_content)
            return LegalBrowser(
                store=store,
                index=LegalFtsIndex(
                    store=store,
                    path=full_fts,
                    dataset_revision=getattr(settings, "DATASET_REVISION", ""),
                ),
            )
    return LegalBrowser.from_settings(settings)


def _search_and_load(
    query: str,
    planned_titles: tuple[_LawTitle, ...],
    settings: Any,
    browser: Any | None,
    deadline: float,
    *,
    max_documents_override: int | None = None,
    max_evidence_override: int | None = None,
    max_tokens_override: int | None = None,
) -> tuple[list[EvidenceChunk], dict[str, Any]]:
    diagnostics: dict[str, Any] = {
        "status": "no_evidence",
        "method": "curated_primary_law_title_metadata_v1",
        "provenance": "pinned_corpus_store",
        "legal_effect_asserted": False,
        "current_effect_status": "unverified",
        "title_searches": [],
        "candidates": 0,
        "corpus_documents_loaded": 0,
        "corpus_document_load_attempts": 0,
        "selected_chunk_count": 0,
    }
    if time.monotonic() >= deadline:
        diagnostics["status"] = "timeout"
        return [], diagnostics
    try:
        selected_browser = _rescue_browser(settings, browser)
    except Exception as error:
        diagnostics.update(status="unavailable", error_type=type(error).__name__)
        return [], diagnostics

    normalized_query = normalize_colloquial_query(query)
    active_normalized = normalize_colloquial_query(_active_turn_text(query))
    max_documents = max(1, int(max_documents_override or _MAX_DOCUMENT_LOADS))
    loaded = 0
    chunks_with_scores: list[
        tuple[int, int, int, int, int, frozenset[str], EvidenceChunk]
    ] = []
    query_topics = extract_official_topic_phrases(normalized_query, limit=6)
    query_terms = set(local_rescue_terms(normalized_query, limit=18))
    active_terms = set(local_rescue_terms(active_normalized, limit=14))
    rental_deposit = "đặt cọc" in query_topics and "thuê nhà" in query_topics
    handover = bool(re.search(r"\b(?:ban giao|tra lai|hoan tra)\b", fold_topic_text(normalized_query)))
    trial_facets = _trial_facets(normalized_query)
    requested_articles = [
        (int(first), int(last or first))
        for first, last in _ARTICLE_REFERENCE.findall(fold_topic_text(normalized_query))
    ]
    requested_clauses = set(re.findall(r"\bkhoan\s+(\d+)\b", fold_topic_text(normalized_query)))
    now = datetime.now(timezone.utc).date()

    for target_index, target in enumerate(planned_titles):
        item: dict[str, Any] = {
            "title_query": target.exact_title if target.exact_title_only else target.document_number,
            "expected_title": target.exact_title,
            "status": "not_found",
        }
        diagnostics["title_searches"].append(item)
        if time.monotonic() >= deadline:
            diagnostics["status"] = "timeout"
            break
        search_limit = _MAX_TITLE_CANDIDATES if target.exact_title_only else 25
        try:
            results = list(selected_browser.search(
                item["title_query"],
                limit=search_limit,
            ) or ())[:search_limit]
        except Exception as error:
            item.update(status="search_error", error_type=type(error).__name__)
            diagnostics["status"] = "search_error"
            continue
        if time.monotonic() >= deadline:
            diagnostics["status"] = "timeout"
            break

        diagnostics["candidates"] += len(results)
        eligible: list[tuple[date, Any, int]] = []
        allowed_types = {fold_topic_text(t) for t in target.legal_types}
        for result in results:
            title = str(_field(result, "title", "") or "").strip()
            folded_title = fold_topic_text(title)
            if target.exact_title_only:
                if folded_title != fold_topic_text(target.exact_title):
                    item["status"] = "title_mismatch"
                    continue
            else:
                if _number_key(_field(result, "document_number")) != _number_key(target.document_number):
                    item["status"] = "document_number_mismatch"
                    continue
                if not folded_title.startswith(fold_topic_text(target.title_base)):
                    item["status"] = "title_mismatch"
                    continue
                if any(fold_topic_text(ex) in folded_title for ex in target.title_exclude):
                    continue
            if fold_topic_text(_field(result, "legal_type", "")) not in allowed_types:
                item["status"] = "legal_type_mismatch"
                continue
            issued = _issuance_date(_field(result, "issuance_date"))
            if issued is None:
                item["status"] = "invalid_issuance_date"
                continue
            if issued > now:
                item["status"] = "future_issuance_date"
                continue
            try:
                document_id = int(_field(result, "document_id"))
            except (TypeError, ValueError):
                item["status"] = "invalid_document_id"
                continue
            if document_id <= 0:
                item["status"] = "invalid_document_id"
                continue
            eligible.append((issued, result, document_id))

        if not eligible:
            continue
        # Issue date orders duplicates; it does not establish legal effect.
        eligible.sort(key=lambda candidate: (candidate[0], -candidate[2]), reverse=True)
        issued, selected, document_id = eligible[0]
        if loaded >= max_documents or time.monotonic() >= deadline:
            diagnostics["status"] = "timeout" if time.monotonic() >= deadline else "load_limit"
            break
        loaded += 1
        diagnostics["corpus_document_load_attempts"] = loaded
        try:
            document = selected_browser.get_document(document_id)
        except Exception as error:
            item.update(status="load_error", error_type=type(error).__name__)
            diagnostics["status"] = "load_error"
            continue
        if document is None:
            item["status"] = "document_missing"
            diagnostics["status"] = "integrity_error"
            continue
        metadata = _field(document, "metadata")
        content = _field(document, "content")
        try:
            stored_id = int(_field(metadata, "document_id"))
        except (TypeError, ValueError):
            stored_id = -1
        metadata_title = str(_field(metadata, "title", "") or "").strip()
        folded_meta_title = fold_topic_text(metadata_title)
        metadata_number = _field(metadata, "document_number")
        hit_number = _field(selected, "document_number")
        metadata_date = _issuance_date(_field(metadata, "issuance_date"))
        title_ok = (
            folded_meta_title == fold_topic_text(target.exact_title)
            if target.exact_title_only
            else folded_meta_title.startswith(fold_topic_text(target.title_base))
            and _number_key(metadata_number) == _number_key(target.document_number)
        )
        if (
            stored_id != document_id
            or not _number_key(hit_number)
            or _number_key(metadata_number) != _number_key(hit_number)
            or not title_ok
            or fold_topic_text(_field(metadata, "legal_type", "")) not in allowed_types
            or metadata_date != issued
            or metadata_date is None
            or metadata_date > now
            or not isinstance(content, str)
            or not content.strip()
        ):
            item["status"] = "metadata_integrity_error"
            diagnostics["status"] = "integrity_error"
            continue
        actual_digest = hashlib.sha256(content.encode("utf-8")).hexdigest()
        stored_digest = str(_field(document, "content_sha256", "") or "").casefold()
        if not re.fullmatch(r"[0-9a-f]{64}", stored_digest) or actual_digest != stored_digest:
            item["status"] = "content_hash_mismatch"
            diagnostics["status"] = "integrity_error"
            continue

        if not assess_source_quality(content)["usable_as_evidence"]:
            item["status"] = "source_quality_rejected"
            diagnostics["status"] = "source_quality_rejected"
            continue

        target_topics = tuple(topic for topic in target.topics if topic in query_topics)
        token_cap = max_tokens_override if max_tokens_override is not None else _MAX_CONTEXT_TOKENS
        max_tokens = min(
            token_cap,
            max(1, int(getattr(settings, "LLM_CONTEXT_MAX_TOKENS", token_cap)))
            if max_tokens_override is None
            else token_cap,
        )
        chunk_max = max(1, int(getattr(settings, "QUERY_CHUNK_MAX_TOKENS", 220)))
        overlap = max(0, int(getattr(settings, "QUERY_CHUNK_OVERLAP_TOKENS", 24)))
        preserve_unit_max_tokens = min(480 if max_tokens_override is None else 700, max(1, max_tokens - 80))
        effective_chunk_max = chunk_max if max_tokens_override is None else max(chunk_max, 420)
        preserve_article_max_tokens = (
            preserve_unit_max_tokens
            if not requested_clauses and max_tokens_override is None
            else None
        )
        group_counts, prepared_chunks = _prepared_chunks_for_document(
            document_id=document_id,
            actual_digest=actual_digest,
            metadata=metadata,
            content=content,
            preserve_unit_max_tokens=preserve_unit_max_tokens,
            preserve_article_max_tokens=preserve_article_max_tokens,
            require_preamble=not bool(requested_articles),
            chunk_max=effective_chunk_max,
            overlap=overlap,
        )
        strict_trial_only = target == _LABOR and "thử việc" in query_topics
        for position, (chunk, folded_chunk, body) in enumerate(prepared_chunks):
            if requested_articles:
                article = _ARTICLE_REFERENCE.search(fold_topic_text(chunk.article or ""))
                if article is None or not any(
                    first <= int(article.group(1)) <= last for first, last in requested_articles
                ):
                    continue
            if requested_clauses and str(chunk.clause) not in requested_clauses:
                continue
            # Preserve existing behavior for _LABOR/_CIVIL mocks; allow opening window of long clauses for large budget rescue.
            if group_counts[(chunk.article, chunk.clause)] > 1:
                if max_tokens_override is None or strict_trial_only:
                    continue
                if position > 0 and prepared_chunks[position - 1][0].article == chunk.article and prepared_chunks[position - 1][0].clause == chunk.clause:
                    continue
            if (
                strict_trial_only
                and not _contains_topic_phrase(chunk.text, "thử việc")
            ):
                continue
            supported = [
                topic
                for topic in target_topics
                if _contains_topic_phrase(chunk.text, topic)
                and matches_legal_situation(normalized_query, chunk.text)
            ]
            if target == _LABOR and trial_facets:
                facet_patterns = {
                    "trial_duration": r"\bthoi gian thu viec\b",
                    "trial_wage": r"\btien luong thu viec\b",
                    "trial_termination": r"\b(?:khong can bao truoc|huy bo hop dong)\b",
                }
                supported.extend(facet for facet in trial_facets
                                 if re.search(facet_patterns[facet], folded_chunk))
            if target == _CIVIL and rental_deposit:
                if (
                    "hop dong thue nha" in folded_chunk
                    and _contains_topic_phrase(chunk.text, "thuê nhà")
                    and "thuê nhà" not in supported
                ):
                    supported.append("thuê nhà")
                if (
                    handover
                    and re.search(r"^dieu\s+\d+\.\s+tra lai tai san thue\b", folded_chunk)
                    and "ben thue" in folded_chunk
                ):
                    supported.append("bàn giao")
            domain_hits = 0
            if not strict_trial_only:
                folded_norm = fold_topic_text(normalized_query)
                rule_matched_any = False
                for q_pat, phrases in target.domain_rules:
                    if re.search(q_pat, folded_norm):
                        for phrase in phrases:
                            fp = fold_topic_text(phrase)
                            if fp and fp in folded_chunk:
                                supported.append(f"rule:{fp}")
                                domain_hits += 4
                                rule_matched_any = True
                if target == _LABOR and not rule_matched_any and not target_topics:
                    for phrase in ("hop dong lao dong", "don phuong cham dut", "thanh toan day du", "hoa giai vien lao dong", "toa an nhan dan"):
                        if phrase in folded_chunk:
                            supported.append(f"kw:{phrase}")
                            domain_hits += 1
                elif target != _LABOR and target != _CIVIL and not rule_matched_any and not target.domain_rules:
                    overlap_active = len(active_terms.intersection(body))
                    if overlap_active >= 2 and matches_legal_situation(normalized_query, chunk.text):
                        supported.append(f"act:{overlap_active}")
            if not supported:
                continue
            overlap_score = len(query_terms.intersection(body)) + len(active_terms.intersection(body)) + domain_hits
            heading_score = _heading_phrase_overlap(normalized_query, chunk.text) + _heading_phrase_overlap(active_normalized, chunk.text)
            keyword_only = int(_is_keyword_only_clause(chunk.text))
            verified = replace(chunk, source_content_sha256=actual_digest)
            chunks_with_scores.append(
                (-len(supported), keyword_only, -heading_score, -overlap_score,
                 (target_index, position), frozenset(supported), verified)
            )
        item.update(status="body_verified", document_loaded=True)
        diagnostics["corpus_documents_loaded"] += 1

    ev_cap = max_evidence_override if max_evidence_override is not None else _MAX_EVIDENCE
    tok_cap = max_tokens_override if max_tokens_override is not None else _MAX_CONTEXT_TOKENS
    max_evidence = min(
        ev_cap,
        max(0, int(getattr(settings, "FINAL_EVIDENCE_LIMIT", ev_cap)))
        if max_evidence_override is None
        else ev_cap,
    )
    max_tokens = min(
        tok_cap,
        max(0, int(getattr(settings, "LLM_CONTEXT_MAX_TOKENS", tok_cap)))
        if max_tokens_override is None
        else tok_cap,
    )
    selected_chunks: list[EvidenceChunk] = []
    used_tokens = 0
    seen: set[tuple[int, str, str]] = set()
    substantive_topics: dict[int, set[str]] = {}
    for _topic_score, keyword_only, _heading_score, _query_score, _position, topics, chunk in chunks_with_scores:
        if not keyword_only:
            substantive_topics.setdefault(chunk.document_id, set()).update(topics)
    ranked_chunks = sorted(chunks_with_scores, key=lambda item: item[:5])
    priority_facets = ("đặt cọc", "thuê nhà", "bàn giao") if rental_deposit else trial_facets
    prioritized = []
    for facet in priority_facets:
        candidates = [item for item in ranked_chunks if facet in item[5]]
        if facet == "bàn giao" and not re.search(
            r"\b(?:cham|tre)\s+(?:tra|ban giao)\b", fold_topic_text(normalized_query)
        ):
            candidates.sort(
                key=lambda item: (
                    "cham tra" in fold_topic_text(item[6].text),
                    "tinh trang" not in fold_topic_text(item[6].text),
                )
            )
        match = candidates[0] if candidates else None
        if match is not None and match not in prioritized:
            prioritized.append(match)
    if len(planned_titles) > 1 and max_evidence_override is not None:
        # Ensure balanced multi-statute representation (up to top 2 chunks per loaded statute in round-robin passes)
        per_doc_cap = 2 if max_evidence_override >= 6 else 1
        doc_counts: Counter[int] = Counter()
        for pass_num in range(1, per_doc_cap + 1):
            for item in ranked_chunks:
                doc_id = item[6].document_id
                if doc_counts[doc_id] < pass_num and item not in prioritized:
                    prioritized.append(item)
                    doc_counts[doc_id] += 1
    for _topic_score, keyword_only, _heading_score, _query_score, _position, topics, chunk in [
        *prioritized, *ranked_chunks
    ]:
        if keyword_only and topics <= substantive_topics.get(chunk.document_id, set()):
            continue
        identity = (chunk.document_id, chunk.citation, chunk.text)
        if identity in seen:
            continue
        context_cost = len(chunk.formatted_context().split())
        reference_cost = len(f"[Tài liệu tham khảo #{len(selected_chunks) + 1}]".split())
        if len(selected_chunks) >= max_evidence or used_tokens + context_cost + reference_cost > max_tokens:
            continue
        selected_chunks.append(chunk)
        seen.add(identity)
        used_tokens += context_cost + reference_cost
    diagnostics.update(
        status="evidence_selected" if selected_chunks else diagnostics["status"],
        selected_chunk_count=len(selected_chunks),
        selected_context_tokens=used_tokens,
    )
    if not selected_chunks and _local_sqlite_absent(settings):
        fb_chunks = _online_body_search_fallback(
            query=query,
            normalized_query=normalized_query,
            settings=settings,
            selected_browser=selected_browser,
            deadline=deadline,
            requested_articles=requested_articles,
            requested_clauses=requested_clauses,
            max_evidence=max_evidence,
            max_tokens=max_tokens,
            diagnostics=diagnostics,
        )
        if fb_chunks:
            return fb_chunks, diagnostics
    return selected_chunks, diagnostics


def _local_sqlite_absent(settings: Any) -> bool:
    if bool(getattr(settings, "SERVERLESS_ONLINE_ONLY", False)):
        return True
    for attr in ("CLEAN_CONTENT_STORE_PATH", "CONTENT_STORE_PATH", "V3_CONTENT_STORE_PATH"):
        candidate = getattr(settings, attr, None)
        if candidate is not None:
            try:
                if Path(candidate).is_file():
                    return False
            except (OSError, TypeError):
                continue
    return True


def _resolve_online_body_index(
    settings: Any,
    browser: Any | None,
    diagnostics: dict[str, Any] | None = None,
) -> tuple[Any, Any]:
    from app.services.qdrant_full_doc_body_search import QdrantFullDocBodySearch

    if browser is not None:
        body_idx = getattr(browser, "_body_index", None)
        if isinstance(body_idx, QdrantFullDocBodySearch):
            return browser, body_idx
    if not _local_sqlite_absent(settings):
        return None, None
    if not bool(getattr(settings, "QDRANT_FULL_DOC_BODY_SEARCH_ENABLED", False)):
        return None, None
    if not (
        (getattr(settings, "QDRANT_URL", None) or "").strip()
        and (getattr(settings, "QDRANT_API_KEY", None) or "").strip()
        and (getattr(settings, "SUPABASE_URL", None) or "").strip()
        and (getattr(settings, "SUPABASE_PUBLISHABLE_KEY", None) or "").strip()
    ):
        return None, None
    try:
        from app.services.legal_browser import LegalBrowser

        online_browser = LegalBrowser.from_settings(settings)
        body_idx = getattr(online_browser, "_body_index", None)
        if isinstance(body_idx, QdrantFullDocBodySearch):
            return online_browser, body_idx
    except Exception as error:
        if diagnostics is not None:
            diagnostics.setdefault("online_body_fallback_errors", []).append(
                {"stage": "resolve_browser", "error_type": type(error).__name__}
            )
        return None, None
    return None, None


def _online_body_search_fallback(
    *,
    query: str,
    normalized_query: str,
    settings: Any,
    selected_browser: Any | None,
    deadline: float,
    requested_articles: list[tuple[int, int]],
    requested_clauses: set[str],
    max_evidence: int,
    max_tokens: int,
    diagnostics: dict[str, Any],
) -> list[EvidenceChunk]:
    from app.services.instrument_registry import SUPERSEDED_INSTRUMENTS

    online_browser, body_index = _resolve_online_body_index(
        settings, selected_browser, diagnostics
    )
    if online_browser is None or body_index is None or time.monotonic() >= deadline:
        return []

    phrases = list(extract_official_topic_phrases(normalized_query, limit=3))
    terms = list(local_rescue_terms(normalized_query, limit=6))
    if not phrases and len(terms) >= 2:
        phrases.append(" ".join(terms[:3]))
    if not phrases:
        return []

    query_years = set(re.findall(r"(?<!\d)(?:19|20)\d{2}(?!\d)", str(query or "")))
    candidate_doc_ids: list[int] = []
    for phrase in phrases[:2]:
        if time.monotonic() >= deadline:
            break
        try:
            rows = body_index.search(
                phrase,
                filters=SimpleNamespace(sort="newest"),
                limit=4,
                offset=0,
            )
        except Exception as error:
            diagnostics.setdefault("online_body_fallback_errors", []).append(
                {"stage": "body_search", "error_type": type(error).__name__}
            )
            continue
        for row in rows or ():
            doc_id = row.get("document_id") if isinstance(row, dict) else getattr(row, "document_id", None)
            if not isinstance(doc_id, int) or doc_id <= 0 or doc_id in candidate_doc_ids:
                continue
            header_fold = fold_topic_text(
                f"{_field(row, 'document_number', '')} {_field(row, 'title', '')}"
            )
            idate = str(_field(row, "issuance_date", "") or "")
            doc_yr = int(idate[:4]) if len(idate) >= 4 and idate[:4].isdecimal() else None
            is_superseded = any(
                any(marker in header_fold for marker in item.markers)
                and (
                    (doc_yr is not None and doc_yr < int(item.before_year) and str(doc_yr) not in query_years)
                    if item.before_year
                    else item.year not in query_years
                )
                for item in SUPERSEDED_INSTRUMENTS
            )
            if is_superseded:
                continue
            candidate_doc_ids.append(doc_id)
        if candidate_doc_ids:
            break

    if not candidate_doc_ids:
        return []

    query_term_set = set(terms)
    scored: list[tuple[int, int, EvidenceChunk]] = []
    loaded_count = 0
    for doc_id in candidate_doc_ids[:2]:
        if time.monotonic() >= deadline:
            break
        try:
            doc = online_browser.get_document(doc_id)
        except Exception as error:
            diagnostics.setdefault("online_body_fallback_errors", []).append(
                {"stage": "load_document", "error_type": type(error).__name__}
            )
            continue
        if doc is None:
            continue
        meta = _field(doc, "metadata")
        content = _field(doc, "content")
        stored_sha = str(_field(doc, "content_sha256", "") or "").casefold()
        if not isinstance(content, str) or not content.strip():
            continue
        actual_sha = hashlib.sha256(content.encode("utf-8")).hexdigest()
        if actual_sha != stored_sha:
            continue
        if not assess_source_quality(content)["usable_as_evidence"]:
            continue
        loaded_count += 1
        raw_chunks = chunk_document(
            meta,
            content,
            max_tokens=max(1, int(getattr(settings, "QUERY_CHUNK_MAX_TOKENS", 220))),
            overlap_tokens=max(0, int(getattr(settings, "QUERY_CHUNK_OVERLAP_TOKENS", 24))),
            preserve_article_max_tokens=320 if not requested_clauses else None,
        )
        for pos, chunk in enumerate(raw_chunks):
            if requested_articles:
                art_m = _ARTICLE_REFERENCE.search(fold_topic_text(chunk.article or ""))
                if art_m is None or not any(
                    lo <= int(art_m.group(1)) <= hi for lo, hi in requested_articles
                ):
                    continue
            if requested_clauses and str(chunk.clause) not in requested_clauses:
                continue
            folded_text = fold_topic_text(chunk.text)
            phrase_hits = sum(1 for p in phrases if fold_topic_text(p) in folded_text)
            chunk_tokens = set(_TOKEN.findall(folded_text))
            overlap_hits = len(query_term_set.intersection(chunk_tokens))
            if phrase_hits == 0 and overlap_hits < 2:
                continue
            scored.append(
                (
                    -(phrase_hits * 4 + overlap_hits),
                    pos,
                    replace(chunk, source_content_sha256=actual_sha),
                )
            )

    scored.sort(key=lambda item: (item[0], item[1]))
    chosen: list[EvidenceChunk] = []
    used = 0
    for _, _, chunk in scored:
        if len(chosen) >= max_evidence:
            break
        cost = len(chunk.formatted_context().split()) + len(
            f"[Tài liệu tham khảo #{len(chosen) + 1}]".split()
        )
        if used + cost > max_tokens:
            continue
        chosen.append(chunk)
        used += cost

    if chosen:
        diagnostics.update(
            status="evidence_selected",
            method="qdrant_full_doc_body_search_fallback_v1",
            corpus_documents_loaded=diagnostics.get("corpus_documents_loaded", 0) + loaded_count,
            selected_chunk_count=len(chosen),
            selected_context_tokens=used,
        )
    return chosen


async def rescue_primary_law_evidence(
    query: str,
    *,
    settings: Any,
    browser: Any | None = None,
    max_documents: int | None = None,
    max_evidence: int | None = None,
    max_tokens: int | None = None,
    allow_unplanned_body_fallback: bool = True,
) -> PrimaryLawRescueResult:
    """Search only curated law titles and verify source text from the selected store."""
    doc_limit = max(1, int(max_documents or _MAX_DOCUMENT_LOADS))
    planned = _planned_titles(query, max_docs=doc_limit)
    diagnostics: dict[str, Any] = {
        "status": "not_applicable",
        "method": "curated_primary_law_title_metadata_v1",
        "provenance": "pinned_corpus_store",
        "legal_effect_asserted": False,
        "current_effect_status": "unverified",
        "title_searches": [],
        "candidates": 0,
        "corpus_documents_loaded": 0,
        "corpus_document_load_attempts": 0,
        "selected_chunk_count": 0,
    }
    if getattr(settings, "USE_LEGACY_FREE_PIPELINE", None) is not False:
        diagnostics["status"] = "bypassed_legacy_lane"
        return PrimaryLawRescueResult((), diagnostics)
    if not planned:
        if (
            allow_unplanned_body_fallback
            and _local_sqlite_absent(settings)
            and _resolve_online_body_index(settings, browser)[1] is not None
        ):
            timeout = 14.0 if max_tokens is not None else _PRIMARY_RESCUE_TIMEOUT_SECONDS
            deadline = time.monotonic() + timeout
            norm_q = normalize_colloquial_query(query)
            req_arts = [
                (int(first), int(last or first))
                for first, last in _ARTICLE_REFERENCE.findall(fold_topic_text(norm_q))
            ]
            req_cls = set(re.findall(r"\bkhoan\s+(\d+)\b", fold_topic_text(norm_q)))
            ev_cap = max_evidence if max_evidence is not None else int(getattr(settings, "FINAL_EVIDENCE_LIMIT", _MAX_EVIDENCE))
            tok_cap = max_tokens if max_tokens is not None else int(getattr(settings, "LLM_CONTEXT_MAX_TOKENS", _MAX_CONTEXT_TOKENS))
            fb_evidence = await asyncio.to_thread(
                _online_body_search_fallback,
                query=query,
                normalized_query=norm_q,
                settings=settings,
                selected_browser=browser,
                deadline=deadline,
                requested_articles=req_arts,
                requested_clauses=req_cls,
                max_evidence=ev_cap,
                max_tokens=tok_cap,
                diagnostics=diagnostics,
            )
            return PrimaryLawRescueResult(tuple(fb_evidence), diagnostics)
        return PrimaryLawRescueResult((), diagnostics)
    planned = tuple(title for title in planned if not _is_explicitly_scoped(query, (title,)))
    if not planned:
        diagnostics["status"] = "bypassed_explicit_scope"
        return PrimaryLawRescueResult((), diagnostics)

    timeout = 14.0 if max_tokens is not None else _PRIMARY_RESCUE_TIMEOUT_SECONDS
    deadline = time.monotonic() + timeout
    task = asyncio.create_task(
        asyncio.to_thread(
            _search_and_load,
            query,
            planned,
            settings,
            browser,
            deadline,
            max_documents_override=max_documents,
            max_evidence_override=max_evidence,
            max_tokens_override=max_tokens,
        )
    )
    try:
        done, _pending = await asyncio.wait(
            {task}, timeout=timeout
        )
    except asyncio.CancelledError:
        task.cancel()
        raise
    if task not in done:
        task.cancel()
        diagnostics["status"] = "timeout"
        return PrimaryLawRescueResult((), diagnostics)
    try:
        evidence, diagnostics = task.result()
    except Exception as error:
        diagnostics["status"] = "unavailable"
        diagnostics["error_type"] = type(error).__name__
        return PrimaryLawRescueResult((), diagnostics)
    return PrimaryLawRescueResult(tuple(evidence), diagnostics)


def prefer_primary_topic_contexts(
    query: str,
    corpus_contexts: list[str],
    primary_contexts: list[str],
    *,
    max_evidence: int = _MAX_EVIDENCE,
) -> list[str]:
    """Replace same-topic corpus passages with verified primary-law passages."""
    if not primary_contexts:
        return list(corpus_contexts)
    from app.services.chat_official_supplement import (
        _topic_evidence_body,
        topic_supporting_contexts,
    )

    topics = extract_official_topic_phrases(query, limit=4)
    if not topics:
        merged: list[str] = []
        for context in (*corpus_contexts, *primary_contexts):
            if context not in merged and len(merged) < max(0, max_evidence):
                merged.append(context)
        return merged

    def supported(context: str) -> set[str]:
        body = _topic_evidence_body(context)
        return {
            topic
            for topic in topics
            if _contains_topic_phrase(body, topic)
            and matches_legal_situation(query, context)
        }

    primary_topics = set().union(*(supported(context) for context in primary_contexts))
    if not primary_topics and corpus_contexts:
        merged = []
        for context in (*corpus_contexts, *primary_contexts):
            if context not in merged and len(merged) < max(0, max_evidence):
                merged.append(context)
        return merged
    retained = [
        context
        for context in corpus_contexts
        if not (supported(context) and supported(context) <= primary_topics)
    ]
    distinct_topic_contexts = list(topic_supporting_contexts(query, retained))
    distinct_topics = set().union(
        *(supported(context) - primary_topics for context in distinct_topic_contexts)
    )
    selected_primary = list(primary_contexts[: max(0, max_evidence)])
    if distinct_topics and max_evidence > 1:
        distinct_slots = min(len(distinct_topic_contexts), max_evidence - 1)
        selected_primary = selected_primary[: max_evidence - distinct_slots]
        distinct_topic_contexts = distinct_topic_contexts[:distinct_slots]
    # Keep verified primary clauses first, but reserve capacity for recognized
    # topics that the primary source does not cover.
    combined = [*selected_primary, *distinct_topic_contexts]
    if max_evidence > 3 and len(combined) < max_evidence:
        for context in corpus_contexts:
            if context not in combined and supported(context):
                combined.append(context)
                if len(combined) >= max_evidence:
                    break
    return combined
