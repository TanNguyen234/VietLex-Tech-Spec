"""Provider-free views of retained workspace state; never infer legal validity."""

import re
from urllib.parse import urldefrag


def source_library(workspace: dict) -> list[dict]:
    groups = {}
    for analysis in reversed((workspace.get("analyses") or [])[-50:]):
        if analysis.get("kind") != "trusted_sources":
            continue
        for index, source in enumerate(
            (analysis.get("result") or {}).get("sources", [])[:3]
        ):
            raw_url = str(source.get("url") or "")
            clean_url = urldefrag(raw_url)[0]
            digest = source.get("document_sha256") or source.get("sha256")
            count = source.get("page_count")
            is_pdf = isinstance(count, int) and 1 <= count <= 200
            key = (clean_url, digest) if is_pdf else (clean_url, "html")
            if key not in groups:
                groups[key] = {
                    "title": source.get("title") or raw_url,
                    "url": clean_url or raw_url,
                    "document_sha256": source.get("document_sha256"),
                    "source_sha256": digest,
                    "page_count": count if is_pdf else None,
                    "read_pages": set(),
                    "attempted_pages": set(),
                    "reads": [],
                    "document_number": source.get("document_number"),
                }
            row = groups[key]
            row["reads"].append(
                {
                    "analysis_id": analysis["analysis_id"],
                    "source_index": index,
                    "page_start": source.get("page_start"),
                    "page_end": source.get("page_end"),
                    "method": source.get("method"),
                    "retrieved_at": source.get("retrieved_at"),
                }
            )
            for page in source.get("pages") or []:
                number = page.get("page")
                if (
                    row["page_count"]
                    and isinstance(number, int)
                    and 1 <= number <= row["page_count"]
                ):
                    row["attempted_pages"].add(number)
                    if str(page.get("text") or "").strip():
                        row["read_pages"].add(number)
    for row in groups.values():
        row["readable_count"] = len(row["read_pages"])
        row["missing_pages"] = sorted(
            set(range(1, (row["page_count"] or 0) + 1)) - row["read_pages"]
        )
        row["unread_pages"] = sorted(
            set(range(1, (row["page_count"] or 0) + 1)) - row["attempted_pages"]
        )
        row["unreadable_pages"] = sorted(row["attempted_pages"] - row["read_pages"])
        row["read_pages"] = sorted(row["read_pages"])
        row["attempted_pages"] = sorted(row["attempted_pages"])
    return list(groups.values())


def workspace_summary(workspace: dict) -> dict:
    evidence = workspace.get("evidence") or []
    analyses = workspace.get("analyses") or []
    statuses = [
        (item.get("review") or {}).get("status", "to_check") for item in evidence
    ]
    return {
        "sources": len(evidence),
        "text_checked": statuses.count("text_checked"),
        "follow_up": statuses.count("follow_up"),
        "to_check": statuses.count("to_check"),
        "documents": len(workspace.get("documents") or []),
        "reports": sum(item.get("kind") == "research_report" for item in analyses),
        "analyses": len(analyses),
    }


def search_saved_sources(workspace: dict, query: str) -> dict:
    if len(query) > 200:
        raise ValueError("source_query_too_long")
    query = " ".join(query.split())
    response = {"query": query, "results": [], "total_matches": 0, "pages_searched": 0}
    if not query:
        return response
    pattern = re.compile(r"\s+".join(re.escape(word) for word in query.split()), re.IGNORECASE)
    seen = set()
    for analysis in reversed((workspace.get("analyses") or [])[-50:]):
        if analysis.get("kind") != "trusted_sources":
            continue
        for index, source in enumerate((analysis.get("result") or {}).get("sources", [])[:3]):
            digest = source.get("document_sha256") or source.get("sha256") or analysis["analysis_id"]
            pages = source.get("pages") or [{"page": None, "text": source.get("text", "")}]
            for page in pages:
                text = str(page.get("text") or "")
                key = (source.get("url"), digest, page.get("page"))
                if key in seen:
                    continue
                seen.add(key)
                if not text.strip():
                    continue
                response["pages_searched"] += 1
                match = pattern.search(text)
                if not match:
                    continue
                response["total_matches"] += 1
                if len(response["results"]) >= 20:
                    continue
                start, end = max(0, match.start() - 150), min(len(text), match.end() + 200)
                quote = text[start:end]
                response["results"].append({
                    "analysis_id": analysis["analysis_id"], "source_index": index,
                    "title": source.get("document_number") or source.get("title") or source.get("url"),
                    "page": page.get("page"), "version_id": digest,
                    "before": text[start:match.start()], "match": match.group(),
                    "after": text[match.end():end], "quote": quote,
                    "can_pin": len(quote) <= 3000 and quote in str(source.get("text") or ""),
                })
    return response
