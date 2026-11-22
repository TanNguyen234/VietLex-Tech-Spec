from __future__ import annotations

import hashlib
from types import SimpleNamespace

import pytest

from app.ingestion.legal_text import DocumentMetadata
from app.services.legal_topic_terms import contains_topic_phrase, normalize_colloquial_query
from app.services.primary_law_rescue import (
    prefer_primary_topic_contexts,
    rescue_primary_law_evidence,
)
from app.services.research_presenter import build_claim_support


INTERNSHIP_QUERY = (
    "Có quy định nào về tiền trợ cấp khi thực tập tại công ty không "
    "hay là công ty có chi tiền trợ cấp hoặc không đều được?"
)


class _SingleLaborBrowser:
    def __init__(self, doc: SimpleNamespace) -> None:
        self._doc = doc

    def search(self, query: str, *, limit: int, filters=None):
        if "Bộ luật Lao động" in query or "45/2019/QH14" in query:
            meta = self._doc.metadata
            return [
                SimpleNamespace(
                    document_id=meta.document_id,
                    document_number=meta.document_number,
                    title=meta.title,
                    source_url=meta.source_url,
                    legal_type=meta.legal_type,
                    issuing_authority=meta.issuing_authority,
                    issuance_date=meta.issuance_date,
                )
            ][:limit]
        return []

    def get_document(self, document_id: int):
        return self._doc if document_id == self._doc.metadata.document_id else None


def _synthetic_blld_2019() -> SimpleNamespace:
    body = (
        "Điều 13. Hợp đồng lao động\n"
        "1. Hợp đồng lao động là sự thỏa thuận giữa người lao động và người sử dụng lao động "
        "về việc làm có trả công, tiền lương, điều kiện lao động, quyền và nghĩa vụ của mỗi bên "
        "trong quan hệ lao động. Trường hợp hai bên thỏa thuận bằng tên gọi khác nhưng có nội dung "
        "thể hiện về việc làm có trả công, tiền lương và sự quản lý, điều hành, giám sát của một bên "
        "thì được coi là hợp đồng lao động.\n"
        "Điều 14. Hình thức hợp đồng lao động\n"
        "1. Hợp đồng lao động phải được giao kết bằng văn bản và được làm thành 02 bản.\n"
        "2. Hai bên có thể giao kết hợp đồng lao động bằng lời nói đối với hợp đồng có thời hạn dưới 01 tháng, "
        "trừ trường hợp quy định tại khoản 2 Điều 18, điểm a khoản 1 Điều 145 và khoản 1 Điều 162 của Bộ luật này.\n"
        "Điều 61. Học nghề, tập nghề để làm việc cho người sử dụng lao động\n"
        "2. Tập nghề để làm việc cho người sử dụng lao động là việc người sử dụng lao động tuyển người vào "
        "để hướng dẫn thực hành công việc, tập làm nghề theo vị trí việc làm tại nơi làm việc. Thời hạn tập nghề không quá 03 tháng.\n"
        "5. Trong thời gian học nghề, tập nghề, nếu người học nghề, người tập nghề trực tiếp hoặc tham gia lao động "
        "thì được người sử dụng lao động trả lương theo mức do hai bên thỏa thuận.\n"
        "Điều 145. Sử dụng người chưa đủ 15 tuổi làm việc\n"
        "1. Khi sử dụng người chưa đủ 15 tuổi làm việc, người sử dụng lao động phải giao kết hợp đồng lao động bằng văn bản.\n"
        "Điều 162. Hợp đồng lao động đối với lao động là người giúp việc gia đình\n"
        "1. Người sử dụng lao động phải giao kết hợp đồng lao động bằng văn bản với lao động là người giúp việc gia đình.\n"
    )
    meta = DocumentMetadata(
        document_id=333670,
        document_number="45/2019/QH14",
        title="Bộ luật Lao động 2019",
        source_url="https://corpus.example.invalid/45-2019",
        legal_type="Bộ luật",
        legal_sectors="Lao động",
        issuing_authority="Quốc hội",
        issuance_date="2019-11-20",
    )
    return SimpleNamespace(
        metadata=meta,
        content=body,
        content_sha256=hashlib.sha256(body.encode("utf-8")).hexdigest(),
    )


def test_internship_alias_and_idempotent_normalization() -> None:
    assert contains_topic_phrase(
        "Điều 61. Học nghề, tập nghề để làm việc cho người sử dụng lao động",
        "thực tập",
    )
    once = normalize_colloquial_query("tiền trợ cấp khi thực tập")
    assert "học nghề" in once
    assert "tập nghề" in once
    assert "thực tập" in once
    twice = normalize_colloquial_query(once)
    assert twice == once


@pytest.mark.asyncio
async def test_primary_rescue_finds_blld_article_61_and_13_over_unrelated_clauses() -> None:
    browser = _SingleLaborBrowser(_synthetic_blld_2019())
    settings = SimpleNamespace(
        USE_LEGACY_FREE_PIPELINE=False,
        LLM_CONTEXT_MAX_TOKENS=2000,
        FINAL_EVIDENCE_LIMIT=6,
        QUERY_CHUNK_MAX_TOKENS=220,
        QUERY_CHUNK_OVERLAP_TOKENS=24,
    )
    res = await rescue_primary_law_evidence(
        INTERNSHIP_QUERY,
        settings=settings,
        browser=browser,
        max_documents=1,
        max_evidence=4,
        max_tokens=1600,
    )
    citations = [chunk.citation for chunk in res.evidence]
    assert any("Điều 61" in c and "Khoản 5" in c for c in citations), citations
    assert any("Điều 13" in c for c in citations), citations
    assert not any("Điều 145" in c or "Điều 162" in c for c in citations), citations


def test_prefer_primary_topic_contexts_drops_offtopic_noise_keeps_complementary_decree() -> None:
    pv_noise = (
        "[36/2021/NĐ-CP, Điều 21]\n"
        "Nguồn: https://example.invalid/36-2021\n"
        "Tiêu đề: Nghị định 36/2021/NĐ-CP về Quy chế quản lý tài chính của Tập đoàn Dầu khí Việt Nam\n"
        "Chi tiền trợ cấp thôi việc tại công ty mẹ."
    )
    decree_15 = (
        "[15/2019/NĐ-CP, Điều 43]\n"
        "Nguồn: https://example.invalid/15-2019\n"
        "Tiêu đề: Nghị định 15/2019/NĐ-CP hướng dẫn Luật giáo dục nghề nghiệp\n"
        "5. Tiếp nhận nhà giáo, học sinh, sinh viên đến thực tập; trả tiền lương khi trực tiếp lao động."
    )
    blld_61 = (
        "[45/2019/QH14, Điều 61, Khoản 5]\n"
        "Nguồn: https://example.invalid/45-2019\n"
        "Tiêu đề: Bộ luật Lao động 2019\n"
        "5. Trong thời gian học nghề, tập nghề, nếu trực tiếp lao động thì được trả lương theo thỏa thuận."
    )

    merged_deep = prefer_primary_topic_contexts(
        INTERNSHIP_QUERY,
        [pv_noise, decree_15],
        [blld_61],
        max_evidence=12,
    )
    assert merged_deep[0] == blld_61
    assert decree_15 in merged_deep
    assert pv_noise not in merged_deep

    # Preserve strict max_evidence=3 replacement behavior
    merged_compact = prefer_primary_topic_contexts(
        INTERNSHIP_QUERY,
        [decree_15],
        [blld_61],
        max_evidence=3,
    )
    assert merged_compact == [blld_61]


def test_build_claim_support_matches_excerpt_clause_and_supports_more_than_10_contexts() -> None:
    decree_15 = (
        "[15/2019/NĐ-CP, Điều 43]\n"
        "Nguồn: https://example.invalid/15-2019\n"
        "Tiêu đề: Nghị định 15/2019/NĐ-CP hướng dẫn Luật giáo dục nghề nghiệp\n"
        "Điều 43. Trách nhiệm của doanh nghiệp 5. Tiếp nhận học sinh, sinh viên đến thực tập và trả lương theo thỏa thuận.\n"
        "6. Trả chi phí đào tạo."
    )
    no_clause_chunk = (
        "[45/2019/QH14, Điều 14]\n"
        "Tiêu đề: Bộ luật Lao động 2019\n"
        "Hợp đồng lao động phải được giao kết bằng văn bản."
    )
    pad = [f"[99/{2000 + i}/NĐ-CP, Điều {i+1}]\nTiêu đề: Văn bản {i}\nNội dung." for i in range(9)]
    ctx_11th = (
        "[45/2019/QH14, Điều 61, Khoản 5]\n"
        "Tiêu đề: Bộ luật Lao động 2019\n"
        "Người tập nghề trực tiếp lao động được trả lương."
    )
    contexts = [decree_15, no_clause_chunk, *pad, ctx_11th]
    assert len(contexts) == 12

    claims = build_claim_support(
        "Doanh nghiệp phải trả tiền lương theo thỏa thuận [15/2019/NĐ-CP, Điều 43, Khoản 5]. "
        "Nghĩa vụ báo cáo [15/2019/NĐ-CP, Điều 43, Khoản 1]. "
        "Giao kết bằng văn bản [45/2019/QH14, Điều 14, Khoản 1]. "
        "Người tập nghề được trả lương [45/2019/QH14, Điều 61, Khoản 5].",
        contexts,
    )

    assert claims[0]["support_state"] == "directly_supported"
    assert claims[0]["evidence_indices"] == [0]
    assert claims[1]["support_state"] == "partially_supported"
    assert claims[1]["evidence_indices"] == [0]
    assert claims[2]["support_state"] == "partially_supported"
    assert claims[2]["evidence_indices"] == [1]
    assert claims[3]["support_state"] == "directly_supported"
    assert claims[3]["evidence_indices"] == [11]
