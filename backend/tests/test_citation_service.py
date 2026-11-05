"""Test cho app/services/citation_service.py (task G4). Không cần Docker/LLM."""
import logging

from app.rag.types import LegalContextItem
from app.schemas.llm import LLMCitation, LLMClauseOutput
from app.services.citation_service import DO_DAI_TRICH_DOAN, kiem_chung

A = "aaaaaaaa-0000-0000-0000-000000000001"
B = "bbbbbbbb-0000-0000-0000-000000000002"
LA = "ffffffff-0000-0000-0000-00000000dead"


def _dieu(ma, article, *, noi_dung="Nội dung điều luật", graph=False):
    return LegalContextItem(
        source_id=ma,
        law="Bộ luật Lao động 2019",
        law_type="labor",
        article=article,
        content=noi_dung,
        retrieval_method="graph" if graph else "vector",
        score=0.9,
        via_relation="REFERENCES" if graph else None,
        expanded_from="ma-goc" if graph else None,
    )


def _output(**kw):
    mau = dict(
        assessment_status="ASSESSED",
        risk_level="HIGH",
        is_violation=True,
        reason="lý do",
        confidence=0.8,
        citations=[],
    )
    mau.update(kw)
    return LLMClauseOutput(**mau)


def test_giu_trich_dan_hop_le_va_dien_du_lieu_tu_kho():
    kq = kiem_chung(
        _output(citations=[LLMCitation(source_id=A)]),
        [_dieu(A, "Điều 25", noi_dung="Thời gian thử việc ...")],
        clause="Thử việc 90 ngày",
        clause_no=1,
    )
    assert kq.assessment_status == "ASSESSED" and kq.risk_level == "HIGH"
    assert kq.clause_no == 1 and kq.content == "Thử việc 90 ngày"
    td = kq.citations[0]
    assert (td.legal_chunk_id, td.law, td.article) == (A, "Bộ luật Lao động 2019", "Điều 25")
    assert td.quote == "Thời gian thử việc ..."  # lấy từ kho, không từ LLM


def test_quote_bi_cat_ngan():
    kq = kiem_chung(
        _output(citations=[LLMCitation(source_id=A)]),
        [_dieu(A, "Điều 25", noi_dung="x" * (DO_DAI_TRICH_DOAN + 500))],
        clause="x",
    )
    assert len(kq.citations[0].quote) == DO_DAI_TRICH_DOAN


def test_source_id_la_bi_loai_va_co_log(caplog):
    with caplog.at_level(logging.WARNING):
        kq = kiem_chung(
            _output(citations=[LLMCitation(source_id=A), LLMCitation(source_id=LA)]),
            [_dieu(A, "Điều 25")],
            clause="x",
        )
    assert [c.legal_chunk_id for c in kq.citations] == [A]
    assert "Bỏ 1 trích dẫn" in caplog.text


def test_het_trich_dan_hop_le_thi_insufficient_evidence():
    kq = kiem_chung(_output(citations=[LLMCitation(source_id=LA)]), [_dieu(A, "Điều 25")], clause="x")
    assert kq.assessment_status == "INSUFFICIENT_EVIDENCE"
    assert (kq.risk_level, kq.is_violation, kq.confidence) == (None, None, None)
    assert kq.citations == []


def test_assessed_khong_co_trich_dan_nao_cung_ha_xuong():
    kq = kiem_chung(_output(), [], clause="x")
    assert kq.assessment_status == "INSUFFICIENT_EVIDENCE" and kq.risk_level is None


def test_trich_dan_trung_chi_giu_mot():
    kq = kiem_chung(
        _output(citations=[LLMCitation(source_id=A), LLMCitation(source_id=A)]),
        [_dieu(A, "Điều 25")],
        clause="x",
    )
    assert len(kq.citations) == 1


def test_llm_da_noi_insufficient_thi_giu_nguyen_ly_do():
    out = _output(
        assessment_status="INSUFFICIENT_EVIDENCE",
        risk_level=None,
        is_violation=None,
        confidence=None,
        reason="Kho không có Điều liên quan",
    )
    kq = kiem_chung(out, [_dieu(A, "Điều 25")], clause="x")
    assert kq.assessment_status == "INSUFFICIENT_EVIDENCE" and kq.reason == "Kho không có Điều liên quan"


def test_dieu_lay_tu_graph_van_hop_le():
    kq = kiem_chung(_output(citations=[LLMCitation(source_id=A)]), [_dieu(A, "Điều 21", graph=True)], clause="x")
    assert kq.assessment_status == "ASSESSED" and kq.citations[0].article == "Điều 21"
