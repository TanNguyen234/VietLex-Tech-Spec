from __future__ import annotations

from collections import OrderedDict
from contextlib import closing
from dataclasses import dataclass
from datetime import date
import json
from pathlib import Path
import re
import sqlite3
import threading
import time
from typing import Any

import httpx

from app.config import system_ssl_context
from app.services.body_search import BodySearchIndex, BodySearchUnavailable
from app.services.remote_body_search import SupabaseBodySearch
from app.services.full_doc_body_search import SupabaseFullDocBodySearch
from app.services.qdrant_full_doc_body_search import QdrantFullDocBodySearch
from app.ingestion.content_store import (
    ContentIntegrityError,
    ContentStore,
    ContentStoreError,
    StoredDocument,
)
from app.ingestion.legal_fts import (
    LegalFtsIndex,
    extract_legal_references,
    extract_short_legal_references,
    normalize_document_number,
)
from app.ingestion.legal_text import DocumentMetadata


LOCAL_QUALITY_QUEUE_TIMEOUT_SECONDS = 45.0
_LOCAL_QUALITY_QUEUE_CACHE_MAX = 64
_LOCAL_QUALITY_QUEUE_CACHE: OrderedDict[tuple[str, int, int, str, int], list[int]] = OrderedDict()
_LOCAL_FILTER_CACHE: OrderedDict[tuple[object, ...], list[int]] = OrderedDict()
_LOCAL_QUALITY_QUEUE_CACHE_LOCK = threading.Lock()
_LOCAL_CORPUS_HEALTH_CACHE: dict[tuple[str, int, int], dict[str, Any]] = {}

_LEGAL_TYPE_PRIORITY = {
    "hiến pháp": 0,
    "bộ luật": 1,
    "luật": 2,
    "pháp lệnh": 3,
    "nghị quyết": 4,
    "nghị định": 5,
    "quyết định": 6,
    "thông tư liên tịch": 7,
    "thông tư": 8,
    "chỉ thị": 9,
}


def _normative_search_sort_key(
    item: DocumentMetadata,
    *,
    short_refs: list[str],
    exact_refs: list[str],
) -> tuple[int, int, int, int]:
    num_norm = normalize_document_number(item.document_number or "")
    if any(num_norm == ref for ref in exact_refs):
        ref_tier = 0
    elif any(num_norm == ref or num_norm.startswith(ref + "/") for ref in short_refs):
        ref_tier = 0
    elif any(ref in num_norm for ref in (*exact_refs, *short_refs)):
        ref_tier = 1
    else:
        ref_tier = 2
    legal_type_key = (item.legal_type or "").strip().casefold()
    type_rank = _LEGAL_TYPE_PRIORITY.get(legal_type_key, 20)
    authority = (item.issuing_authority or "").casefold()
    is_local_body = (
        any(tag in num_norm for tag in ("-UBND", "-HĐND", "-HDND", "-TU", "-QU"))
        or "ủy ban nhân dân" in authority
        or "hội đồng nhân dân" in authority
        or "ubnd" in authority
        or "hđnd" in authority
    )
    locality_penalty = 1 if is_local_body else 0
    return (ref_tier, locality_penalty, type_rank, item.document_id)


@dataclass(frozen=True)
class LegalSearchResult:
    document_id: int
    document_number: str
    title: str
    source_url: str
    legal_type: str
    issuing_authority: str
    issuance_date: str | None
    legal_sectors: str = ""


@dataclass(frozen=True)
class SearchFilters:
    legal_type: str = ""
    authority: str = ""
    issued_from: str = ""
    issued_to: str = ""
    sort: str = "default"
    sector: str = ""

    def __post_init__(self):
        for value in (self.issued_from, self.issued_to):
            if value and date.fromisoformat(value).isoformat() != value:
                raise ValueError("invalid_date")
        if self.issued_from and self.issued_to and self.issued_from > self.issued_to:
            raise ValueError("invalid_date_range")
        if self.sort not in {"default", "newest", "oldest"}:
            raise ValueError("invalid_sort")
        if len(self.sector) > 100:
            raise ValueError("invalid_sector")

    @property
    def active(self):
        return bool(
            self.legal_type
            or self.authority
            or self.issued_from
            or self.issued_to
            or self.sort != "default"
            or self.sector
        )


_CANONICAL_LEGAL_TYPES = frozenset(
    {
        "Hiến pháp",
        "Bộ luật",
        "Luật",
        "Pháp lệnh",
        "Nghị quyết",
        "Nghị định",
        "Quyết định",
        "Thông tư",
        "Thông tư liên tịch",
        "Chỉ thị",
        "Công văn",
        "Hướng dẫn",
        "Văn bản hợp nhất",
        "Điều ước quốc tế",
    }
)

_CANONICAL_AUTHORITIES = frozenset(
    {
        "Quốc hội",
        "Ủy ban Thường vụ Quốc hội",
        "Chính phủ",
        "Thủ tướng Chính phủ",
        "Chủ tịch nước",
        "Tòa án nhân dân tối cao",
        "Hội đồng Thẩm phán Tòa án nhân dân tối cao",
        "Viện kiểm sát nhân dân tối cao",
        "Bộ Tư pháp",
        "Bộ Tài chính",
        "Bộ Lao động - Thương binh và Xã hội",
        "Bộ Công an",
        "Bộ Xây dựng",
        "Bộ Tài nguyên và Môi trường",
        "Bộ Kế hoạch và Đầu tư",
        "Bộ Công Thương",
        "Bộ Giao thông vận tải",
        "Bộ Y tế",
        "Bộ Giáo dục và Đào tạo",
        "Bộ Nội vụ",
        "Ngân hàng Nhà nước Việt Nam",
    }
)


def _sanitize_postgrest_literal(value: str) -> str:
    return " ".join(
        value.replace("*", " ")
        .replace("%", " ")
        .replace("_", " ")
        .replace("\\", " ")
        .replace(",", " ")
        .replace("(", " ")
        .replace(")", " ")
        .replace('"', " ")
        .split()
    )


def _postgrest_text_match(value: str, canonical: frozenset[str]) -> str | None:
    cleaned = value.strip()
    if not cleaned:
        return None
    if cleaned in canonical:
        return "eq." + cleaned
    safe = _sanitize_postgrest_literal(cleaned)
    if not safe:
        return None
    return "ilike." + safe


class LegalBrowserBackendError(RuntimeError):
    def __init__(self, message: str, *, status_code: int | None = None) -> None:
        super().__init__(message)
        self.status_code = status_code


class SupabaseLegalStore:
    _METADATA_FIELDS = (
        "document_id,document_number,title,source_url,legal_type,"
        "legal_sectors,issuing_authority,issuance_date"
    )
    _DOCUMENT_FIELDS = (
        f"{_METADATA_FIELDS},content,content_sha256,content_store_key,quality_flags"
    )

    def __init__(
        self,
        *,
        url: str,
        publishable_key: str,
        client: httpx.Client | None = None,
    ) -> None:
        normalized_url = url.rstrip("/")
        if not normalized_url or not publishable_key:
            raise ValueError("Supabase URL and publishable key are required")
        self._endpoint = f"{normalized_url}/rest/v1/legal_documents"
        self._client = client or httpx.Client(
            headers={
                "apikey": publishable_key,
                "authorization": f"Bearer {publishable_key}",
            },
            verify=system_ssl_context(),
            timeout=httpx.Timeout(10.0),
        )
        if client is not None:
            self._client.headers.update(
                {
                    "apikey": publishable_key,
                    "authorization": f"Bearer {publishable_key}",
                }
            )

    def _get(self, params: dict[str, str]) -> list[dict[str, Any]]:
        try:
            for attempt in range(2):
                try:
                    response = self._client.get(self._endpoint, params=params)
                    break
                except httpx.TransportError:
                    if attempt == 1:
                        raise
                    time.sleep(0.15)
            response.raise_for_status()
            payload = response.json()
        except httpx.HTTPStatusError as error:
            raise LegalBrowserBackendError(
                "Supabase legal-document request failed.",
                status_code=error.response.status_code,
            ) from error
        except (httpx.HTTPError, ValueError) as error:
            raise LegalBrowserBackendError(
                "Supabase legal-document request failed."
            ) from error
        if not isinstance(payload, list):
            raise LegalBrowserBackendError(
                "Supabase legal-document response was not a row list."
            )
        return payload

    def count_documents(self) -> int:
        try:
            for attempt in range(2):
                try:
                    response = self._client.head(
                        self._endpoint,
                        params={"select": "document_id", "limit": "0"},
                        headers={"Prefer": "count=exact"},
                    )
                    break
                except httpx.TransportError:
                    if attempt == 1:
                        raise
                    time.sleep(0.15)
            response.raise_for_status()
            count = response.headers.get("content-range", "").split("/")[-1]
            if not count.isdecimal():
                raise ValueError("invalid_source_count")
            return int(count)
        except (httpx.HTTPError, ValueError) as error:
            raise LegalBrowserBackendError("Supabase legal-document count failed.") from error

    @staticmethod
    def _metadata(row: dict[str, Any]) -> DocumentMetadata:
        return DocumentMetadata(
            document_id=int(row["document_id"]),
            document_number=str(row["document_number"]),
            title=str(row["title"]),
            source_url=str(row["source_url"]),
            legal_type=str(row["legal_type"]),
            legal_sectors=str(row["legal_sectors"]),
            issuing_authority=str(row["issuing_authority"]),
            issuance_date=(
                str(row["issuance_date"])
                if row.get("issuance_date") is not None
                else None
            ),
        )

    def search(self, query: str, *, limit: int, filters: SearchFilters | None = None, offset: int = 0) -> list[int]:
        references = list(dict.fromkeys(extract_legal_references(query)))
        safe_query = " ".join(
            query.replace("*", " ")
            .replace(",", " ")
            .replace("(", " ")
            .replace(")", " ")
            .replace('"', " ")
            .split()
        )
        if not safe_query and not references and not (filters and filters.active):
            return []
        params = {
                "select": "document_id",
                "order": "document_id.asc",
                "limit": str(limit),
            }
        if offset:
            params["offset"] = str(offset)
        if references:
            if len(references) == 1:
                params["document_number"] = "ilike." + references[0]
            else:
                params["or"] = "(" + ",".join(f"document_number.ilike.{ref}" for ref in references) + ")"
        elif safe_query:
            params["or"] = f"(document_number.ilike.*{safe_query}*,title.ilike.*{safe_query}*)"
        if filters:
            if filters.legal_type:
                type_match = _postgrest_text_match(
                    filters.legal_type, _CANONICAL_LEGAL_TYPES
                )
                if type_match is None:
                    return []
                params["legal_type"] = type_match
            if filters.authority:
                auth_match = _postgrest_text_match(
                    filters.authority, _CANONICAL_AUTHORITIES
                )
                if auth_match is None:
                    return []
                params["issuing_authority"] = auth_match
            if filters.sector:
                safe_sector = _sanitize_postgrest_literal(filters.sector)
                if not safe_sector:
                    return []
                params["legal_sectors"] = f"ilike.*{safe_sector}*"
            dates = []
            if filters.issued_from:
                dates.append("issuance_date.gte." + filters.issued_from)
            if filters.issued_to:
                dates.append("issuance_date.lte." + filters.issued_to)
            if dates:
                params["and"] = "(" + ",".join(dates) + ")"
            if filters.sort != "default":
                direction = "desc" if filters.sort == "newest" else "asc"
                params["order"] = f"issuance_date.{direction}.nullslast,document_id.asc"
        rows = self._get(params)
        return [int(row["document_id"]) for row in rows]

    def get_metadata_many(
        self, document_ids: list[int]
    ) -> dict[int, DocumentMetadata]:
        if not document_ids:
            return {}
        rows = self._get(
            {
                "select": self._METADATA_FIELDS,
                "document_id": f"in.({','.join(map(str, document_ids))})",
            }
        )
        metadata = [self._metadata(row) for row in rows]
        return {item.document_id: item for item in metadata}

    def get_many(self, document_ids: list[int]) -> dict[int, StoredDocument]:
        if not document_ids:
            return {}
        rows = self._get(
            {
                "select": self._DOCUMENT_FIELDS,
                "document_id": f"in.({','.join(map(str, document_ids))})",
            }
        )
        documents = [
            StoredDocument(
                metadata=self._metadata(row),
                content=str(row["content"]),
                content_sha256=str(row["content_sha256"]),
                content_store_key=str(row["content_store_key"]),
                quality_flags=tuple(row.get("quality_flags") or ()),
            )
            for row in rows
        ]
        return {item.metadata.document_id: item for item in documents}


def local_legal_index_ready(
    settings: Any, content_path: Path, fts_path: Path
) -> bool:
    content_path = Path(content_path)
    fts_path = Path(fts_path)
    if not content_path.is_file() or not fts_path.is_file():
        return False
    try:
        return LegalFtsIndex(
            store=ContentStore(content_path),
            path=fts_path,
            dataset_revision=getattr(settings, "DATASET_REVISION", ""),
        ).is_ready()
    except ContentStoreError:
        return False


def clean_derivative_matches_settings(settings: Any, content_path: Path) -> bool:
    """Accept only a complete derivative of this configured base and revision."""
    content_path = Path(content_path)
    base_path = getattr(settings, "CONTENT_STORE_PATH", None)
    if not content_path.is_file() or base_path is None:
        return False
    try:
        with closing(
            sqlite3.connect(content_path.resolve().as_uri() + "?mode=ro", uri=True)
        ) as connection:
            metadata = dict(
                connection.execute("SELECT key,value FROM build_metadata").fetchall()
            )
        report = json.loads(metadata["build_report"])
        raw_report = json.loads(metadata["raw_build_report"])
        raw_count = int(raw_report["joined_count"])
        raw_sparse_average = float(raw_report["average_sparse_document_length"])
        expected_count = int(getattr(settings, "EXPECTED_DOCUMENT_COUNT"))
        overlay_count = int(metadata["clean_overlay_document_count"])
        return (
            metadata.get("status") == "complete"
            and metadata.get("clean_derivative_status") == "complete"
            and metadata.get("clean_dataset_revision")
            == getattr(settings, "DATASET_REVISION", None)
            and Path(metadata["clean_base_store_path"]).resolve()
            == Path(base_path).resolve()
            and re.fullmatch(
                r"[0-9a-f]{64}", metadata["clean_overlay_manifest_sha256"]
            ) is not None
            and overlay_count == 189
            and isinstance(raw_report, dict)
            and raw_count == expected_count
            and raw_sparse_average
            == float(getattr(settings, "V3_AVERAGE_SPARSE_DOCUMENT_LENGTH"))
            and int(report["joined_count"]) == expected_count
            and int(report["metadata_count"]) == expected_count
            and int(report["content_count"]) == expected_count
            and float(report["average_sparse_document_length"])
            == raw_sparse_average
        )
    except (OSError, sqlite3.Error, KeyError, TypeError, ValueError):
        return False


def clean_body_index_ready(
    content_path: Path, body_index_path: Path
) -> bool:
    """Match adjacent body FTS coverage to the derivative's ready metadata."""
    content_path = Path(content_path)
    body_index_path = Path(body_index_path)
    if not body_index_path.is_file():
        return False
    try:
        with closing(
            sqlite3.connect(content_path.resolve().as_uri() + "?mode=ro", uri=True)
        ) as connection:
            metadata = dict(
                connection.execute("SELECT key,value FROM build_metadata").fetchall()
            )
        coverage = BodySearchIndex(body_index_path).coverage()
        return (
            metadata.get("clean_derivative_status") == "complete"
            and int(coverage["document_count"]) == 4_989
            and int(metadata["clean_body_index_document_count"])
            == int(coverage["document_count"])
            and int(metadata["clean_body_index_passage_count"])
            == int(coverage["passage_count"])
            and metadata["clean_body_index_source_sha256"]
            == coverage["source_sha256"]
            and re.fullmatch(r"[0-9a-f]{64}", coverage["source_sha256"])
            is not None
        )
    except (
        OSError,
        sqlite3.Error,
        KeyError,
        TypeError,
        ValueError,
        BodySearchUnavailable,
    ):
        return False


def local_legal_paths(settings: Any) -> tuple[Path, Path, bool]:
    use_v3 = getattr(settings, "USE_LEGACY_FREE_PIPELINE", None) is False
    content_path = (
        settings.V3_CONTENT_STORE_PATH if use_v3 else settings.CONTENT_STORE_PATH
    )
    fts_path = settings.V3_LEGAL_FTS_PATH if use_v3 else settings.LEGAL_FTS_PATH
    full_corpus_selected = not use_v3
    if use_v3 and getattr(settings, "APP_ENV", None) == "development":
        clean_content_path = getattr(settings, "CLEAN_CONTENT_STORE_PATH", None)
        if (
            clean_content_path is not None
            and clean_derivative_matches_settings(settings, clean_content_path)
        ):
            full_fts_path = settings.LEGAL_FTS_PATH
            if local_legal_index_ready(settings, clean_content_path, full_fts_path):
                return Path(clean_content_path), full_fts_path, True
        full_content_path = settings.CONTENT_STORE_PATH
        full_fts_path = settings.LEGAL_FTS_PATH
        if local_legal_index_ready(settings, full_content_path, full_fts_path):
            return full_content_path, full_fts_path, True
    return content_path, fts_path, full_corpus_selected


def should_use_supabase_legal_store(
    settings: Any,
    *,
    local_content_path: Path | None = None,
    local_fts_path: Path | None = None,
    local_index_ready: bool | None = None,
) -> bool:
    if getattr(settings, "SERVERLESS_ONLINE_ONLY", False):
        return True
    if getattr(settings, "APP_ENV", None) != "development":
        return False
    if not (
        (getattr(settings, "SUPABASE_URL", None) or "").strip()
        and (getattr(settings, "SUPABASE_PUBLISHABLE_KEY", None) or "").strip()
    ):
        return False
    if local_content_path is None or local_fts_path is None:
        local_content_path, local_fts_path, full_corpus_selected = (
            local_legal_paths(settings)
        )
        if (
            local_index_ready is None
            and getattr(settings, "USE_LEGACY_FREE_PIPELINE", None) is False
            and full_corpus_selected
        ):
            local_index_ready = True
    if local_index_ready is None:
        local_index_ready = local_legal_index_ready(
            settings, local_content_path, local_fts_path
        )
    return not local_index_ready


class LegalBrowser:
    def __init__(self, *, store: Any, index: Any, body_index=None) -> None:
        self._store = store
        self._index = index
        self._body_index = body_index

    @classmethod
    def from_settings(cls, settings: Any) -> "LegalBrowser":
        def supabase_browser() -> "LegalBrowser":
            store = SupabaseLegalStore(
                url=(getattr(settings, "SUPABASE_URL", None) or "").strip(),
                publishable_key=(
                    getattr(settings, "SUPABASE_PUBLISHABLE_KEY", None) or ""
                ).strip(),
            )
            body_index = None
            if getattr(settings, "QDRANT_FULL_DOC_BODY_SEARCH_ENABLED", False):
                body_index = QdrantFullDocBodySearch(
                    url=settings.QDRANT_URL,
                    api_key=settings.QDRANT_API_KEY,
                    collection=settings.QDRANT_FULL_DOC_BODY_COLLECTION,
                    store=store,
                )
            elif getattr(settings, "SUPABASE_BODY_SEARCH_ENABLED", False):
                body_index = SupabaseFullDocBodySearch(
                    url=settings.SUPABASE_URL,
                    publishable_key=settings.SUPABASE_PUBLISHABLE_KEY,
                    client=store._client,
                )
            return cls(store=store, index=store, body_index=body_index)
        if getattr(settings, "SERVERLESS_ONLINE_ONLY", False):
            return supabase_browser()
        content_path, fts_path, full_corpus_selected = local_legal_paths(settings)
        local_index_was_validated = (
            getattr(settings, "APP_ENV", None) == "development"
            and getattr(settings, "USE_LEGACY_FREE_PIPELINE", None) is False
            and full_corpus_selected
        )
        if should_use_supabase_legal_store(
            settings,
            local_content_path=content_path,
            local_fts_path=fts_path,
            local_index_ready=True if local_index_was_validated else None,
        ):
            return supabase_browser()
        store = ContentStore(content_path)
        body_index_path = content_path.with_name("legal_body_fts.sqlite3")
        if (
            full_corpus_selected
            and getattr(settings, "APP_ENV", None) == "development"
        ):
            clean_content_path = getattr(settings, "CLEAN_CONTENT_STORE_PATH", None)
            clean_body_ready = (
                clean_content_path is not None
                and Path(content_path).resolve() == Path(clean_content_path).resolve()
                and clean_body_index_ready(
                    content_path,
                    Path(content_path).with_name("legal_body_fts.sqlite3"),
                )
            )
            if clean_body_ready:
                body_index_path = Path(content_path).with_name(
                    "legal_body_fts.sqlite3"
                )
            v3_body_index_path = settings.V3_CONTENT_STORE_PATH.with_name(
                "legal_body_fts.sqlite3"
            )
            if v3_body_index_path.is_file() and not clean_body_ready:
                body_index_path = v3_body_index_path
        return cls(
            store=store,
            body_index=BodySearchIndex(body_index_path),
            index=LegalFtsIndex(
                store=store, path=fts_path, dataset_revision=settings.DATASET_REVISION
            ),
        )

    def body_coverage(self):
        if self._body_index is None:
            return None
        try:
            return self._body_index.coverage()
        except BodySearchUnavailable:
            return None

    def search_body(self, query, *, filters=None, limit=20, offset=0):
        if self._body_index is None:
            raise BodySearchUnavailable("body_index_unavailable")
        hits = self._body_index.search(query, filters=filters, limit=limit, offset=offset)
        if isinstance(self._body_index, (SupabaseBodySearch, SupabaseFullDocBodySearch, QdrantFullDocBodySearch)):
            # The remote adapter validates the current source before returning results.
            return hits
        try:
            current = self._store.get_many(list({hit["document_id"] for hit in hits}))
        except (sqlite3.Error, ContentIntegrityError) as error:
            raise BodySearchUnavailable("body_source_unavailable") from error
        if any(
            hit["document_id"] not in current
            or current[hit["document_id"]].content_sha256 != hit["content_sha256"]
            for hit in hits
        ):
            raise BodySearchUnavailable("body_index_stale")
        return hits

    def search(self, query: str, limit: int = 20, *, filters: SearchFilters | None = None, offset: int = 0) -> list[LegalSearchResult]:
        normalized = query.strip()
        bounded_limit = max(1, min(int(limit), 50))
        if not 0 <= offset <= 1000:
            raise ValueError("invalid_search_offset")
        if not normalized and not (filters and filters.active):
            return []
        exact_refs = extract_legal_references(normalized) if normalized else []
        short_refs = extract_short_legal_references(normalized) if (normalized and not exact_refs) else []
        rerank_number_hits = (not filters or filters.sort == "default") and bool(
            short_refs or (exact_refs and isinstance(self._index, (LegalFtsIndex, SupabaseLegalStore)))
        )
        local_fts_rerank = rerank_number_hits and not (filters and filters.active) and isinstance(self._index, LegalFtsIndex)
        fetch_limit = max(bounded_limit, 60) if rerank_number_hits else bounded_limit
        fetch_offset = 0 if (local_fts_rerank or (rerank_number_hits and offset > 0 and bounded_limit + offset <= 60)) else offset
        if filters and filters.active:
            document_ids = (
                self._index.search(normalized, limit=fetch_limit, filters=filters, offset=fetch_offset)
                if isinstance(self._index, SupabaseLegalStore)
                else self._filtered_local_ids(normalized, filters, fetch_limit, fetch_offset)
            )
        else:
            if isinstance(self._index, SupabaseLegalStore):
                document_ids = self._index.search(normalized, limit=fetch_limit, offset=fetch_offset)
            elif rerank_number_hits and isinstance(self._index, LegalFtsIndex):
                document_ids = self._index.search(normalized, limit=max(bounded_limit + offset, 60))
            else:
                document_ids = self._index.search(normalized, limit=fetch_limit + fetch_offset)[fetch_offset:]
        metadata = self._store.get_metadata_many(document_ids)
        items = [
            item
            for document_id in document_ids
            if (item := metadata.get(document_id)) is not None
        ]
        if rerank_number_hits and items:
            items.sort(
                key=lambda item: _normative_search_sort_key(
                    item, short_refs=short_refs, exact_refs=exact_refs
                )
            )
            if fetch_offset == 0:
                items = items[offset : offset + bounded_limit]
            else:
                items = items[:bounded_limit]
        return [
            LegalSearchResult(
                document_id=item.document_id,
                document_number=item.document_number,
                title=item.title,
                source_url=item.source_url,
                legal_type=item.legal_type,
                issuing_authority=item.issuing_authority,
                issuance_date=item.issuance_date,
                legal_sectors=item.legal_sectors,
            )
            for item in items
        ]

    def get_document(self, document_id: int):
        return self._store.get_many([document_id]).get(document_id)

    def quality_queue(self, issue: str, *, offset: int = 0):
        if issue not in {"missing_date", "missing_source"} or not 0 <= offset <= 100_000:
            raise ValueError("invalid_quality_filter")
        if isinstance(self._store, SupabaseLegalStore):
            params = {"select": self._store._METADATA_FIELDS, "order": "document_id.asc", "limit": "50", "offset": str(offset)}
            if issue == "missing_date":
                params["issuance_date"] = "is.null"
            else:
                params["or"] = "(source_url.is.null,source_url.eq.)"
            return [self._store._metadata(row) for row in self._store._get(params)]
        condition = "issuance_date IS NULL OR issuance_date = ''" if issue == "missing_date" else "source_url IS NULL OR source_url = ''"
        try:
            resolved = self._store.path.resolve()
            stat_result = resolved.stat()
        except OSError as error:
            raise LegalBrowserBackendError("Local quality queue unavailable.") from error
        cache_key = (str(resolved), stat_result.st_mtime_ns, stat_result.st_size, issue, offset)
        with _LOCAL_QUALITY_QUEUE_CACHE_LOCK:
            cached = _LOCAL_QUALITY_QUEUE_CACHE.get(cache_key)
            if cached is not None:
                _LOCAL_QUALITY_QUEUE_CACHE.move_to_end(cache_key)
                ids = list(cached)
            else:
                ids = None
        if ids is None:
            try:
                with closing(sqlite3.connect(resolved.as_uri() + "?mode=ro", uri=True)) as connection:
                    deadline = time.monotonic() + LOCAL_QUALITY_QUEUE_TIMEOUT_SECONDS
                    connection.set_progress_handler(lambda: time.monotonic() > deadline, 10_000)
                    ids = [row[0] for row in connection.execute("SELECT document_id FROM metadata WHERE " + condition + " ORDER BY document_id LIMIT 50 OFFSET ?", (offset,))]
            except sqlite3.Error as error:
                raise LegalBrowserBackendError("Local quality queue unavailable.") from error
            with _LOCAL_QUALITY_QUEUE_CACHE_LOCK:
                _LOCAL_QUALITY_QUEUE_CACHE[cache_key] = list(ids)
                _LOCAL_QUALITY_QUEUE_CACHE.move_to_end(cache_key)
                while len(_LOCAL_QUALITY_QUEUE_CACHE) > _LOCAL_QUALITY_QUEUE_CACHE_MAX:
                    _LOCAL_QUALITY_QUEUE_CACHE.popitem(last=False)
        if not ids:
            return []
        metadata = self._store.get_metadata_many(ids)
        return [metadata[value] for value in ids if value in metadata]

    def corpus_health_summary(self) -> dict[str, Any]:
        if isinstance(self._store, SupabaseLegalStore):
            try:
                total: int | None = self._store.count_documents()
            except LegalBrowserBackendError:
                total = None
            return {
                "total_documents": total,
                "missing_date_count": None,
                "missing_source_count": None,
                "backend": "Supabase online",
            }
        if not hasattr(self._store, "path"):
            return {
                "total_documents": None,
                "missing_date_count": None,
                "missing_source_count": None,
                "backend": "Supabase online",
            }
        resolved = Path(self._store.path).resolve()
        try:
            stat = resolved.stat()
        except OSError as error:
            raise LegalBrowserBackendError("Local corpus health summary unavailable.") from error
        cache_key = (str(resolved), stat.st_mtime_ns, stat.st_size)
        with _LOCAL_QUALITY_QUEUE_CACHE_LOCK:
            cached = _LOCAL_CORPUS_HEALTH_CACHE.get(cache_key)
            if cached is not None:
                return dict(cached)
        try:
            with closing(sqlite3.connect(resolved.as_uri() + "?mode=ro", uri=True)) as connection:
                deadline = time.monotonic() + LOCAL_QUALITY_QUEUE_TIMEOUT_SECONDS
                connection.set_progress_handler(lambda: time.monotonic() > deadline, 10_000)
                row = connection.execute(
                    "SELECT COUNT(*), "
                    "SUM(CASE WHEN issuance_date IS NULL OR TRIM(issuance_date) = '' THEN 1 ELSE 0 END), "
                    "SUM(CASE WHEN source_url IS NULL OR TRIM(source_url) = '' THEN 1 ELSE 0 END) "
                    "FROM metadata"
                ).fetchone()
        except sqlite3.Error as error:
            raise LegalBrowserBackendError("Local corpus health summary unavailable.") from error
        summary = {
            "total_documents": int((row[0] if row else 0) or 0),
            "missing_date_count": int((row[1] if row else 0) or 0),
            "missing_source_count": int((row[2] if row else 0) or 0),
            "backend": "SQLite local",
        }
        with _LOCAL_QUALITY_QUEUE_CACHE_LOCK:
            _LOCAL_CORPUS_HEALTH_CACHE[cache_key] = dict(summary)
        return summary

    def _filtered_local_ids(self, query: str, filters: SearchFilters, limit: int, offset: int = 0) -> list[int]:
        # Filter the metadata relation before LIMIT; pre-narrow text queries via FTS5.
        clauses, values = [], []
        references = list(dict.fromkeys(extract_legal_references(query)))
        short_refs = extract_short_legal_references(query) if (query and not references) else []
        if (references or short_refs or query) and isinstance(self._index, LegalFtsIndex):
            fts_candidates = self._index.search(query, limit=2000)
            if not fts_candidates:
                return []
            clauses.append("document_id IN (" + ",".join("?" for _ in fts_candidates) + ")")
            values.extend(fts_candidates)
        elif references:
            clauses.append("REPLACE(UPPER(document_number), ' ', '') IN (" + ",".join("?" for _ in references) + ")")
            values.extend(references)
        elif short_refs:
            ref_clauses = []
            for sref in short_refs:
                ref_clauses.append("REPLACE(UPPER(document_number), ' ', '') LIKE ? ESCAPE '\\'")
                values.append(f"{sref}/%")
            clauses.append("(" + " OR ".join(ref_clauses) + ")")
        elif query:
            phrase = "%" + query.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_") + "%"
            clauses.append("(document_number LIKE ? ESCAPE '\\' OR title LIKE ? ESCAPE '\\')")
            values.extend([phrase, phrase])
        if filters.legal_type:
            clauses.append("VI_FOLD(legal_type) = ?")
            values.append(filters.legal_type.casefold())
        if filters.authority:
            clauses.append("VI_FOLD(issuing_authority) = ?")
            values.append(filters.authority.casefold())
        if filters.issued_from:
            clauses.append("issuance_date >= ?")
            values.append(filters.issued_from)
        if filters.issued_to:
            clauses.append("issuance_date <= ?")
            values.append(filters.issued_to)
        if filters.sector:
            clauses.append("(INSTR(COALESCE(legal_sectors, ''), ?) > 0 OR INSTR(VI_FOLD(COALESCE(legal_sectors, '')), ?) > 0)")
            values.extend([filters.sector, filters.sector.casefold()])
        order = {"default": "document_id ASC", "newest": "issuance_date IS NULL, issuance_date DESC, document_id ASC", "oldest": "issuance_date IS NULL, issuance_date ASC, document_id ASC"}[filters.sort]
        sql = "SELECT document_id FROM metadata WHERE " + (" AND ".join(clauses) or "1") + f" ORDER BY {order} LIMIT ? OFFSET ?"
        cache_key: tuple[object, ...] | None = None
        resolved_path = Path(self._store.path).resolve()
        try:
            stat_result = resolved_path.stat()
            if not query:
                cache_key = (
                    str(resolved_path),
                    stat_result.st_mtime_ns,
                    stat_result.st_size,
                    filters.legal_type.casefold(),
                    filters.authority.casefold(),
                    filters.issued_from,
                    filters.issued_to,
                    filters.sector.casefold(),
                    filters.sort,
                    limit,
                    offset,
                )
        except OSError:
            stat_result = None
        if cache_key is not None:
            with _LOCAL_QUALITY_QUEUE_CACHE_LOCK:
                cached = _LOCAL_FILTER_CACHE.get(cache_key)
                if cached is not None:
                    _LOCAL_FILTER_CACHE.move_to_end(cache_key)
                    return list(cached)
        try:
            with closing(sqlite3.connect(resolved_path.as_uri() + "?mode=ro", uri=True)) as connection:
                connection.create_function("VI_FOLD", 1, lambda s: str(s).casefold() if s is not None else "")
                deadline = time.monotonic() + (10.0 if not query else 3.0)
                connection.set_progress_handler(lambda: time.monotonic() > deadline, 10_000)
                rows = [row[0] for row in connection.execute(sql, [*values, limit, offset])]
        except sqlite3.Error as error:
            raise LegalBrowserBackendError("Local filtered search failed.") from error
        if cache_key is not None:
            with _LOCAL_QUALITY_QUEUE_CACHE_LOCK:
                _LOCAL_FILTER_CACHE[cache_key] = list(rows)
                _LOCAL_FILTER_CACHE.move_to_end(cache_key)
                while len(_LOCAL_FILTER_CACHE) > _LOCAL_QUALITY_QUEUE_CACHE_MAX:
                    _LOCAL_FILTER_CACHE.popitem(last=False)
        return rows
