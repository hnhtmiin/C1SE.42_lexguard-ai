"""Kiểm thử rag_service (V3) + facade ai_analysis (V5) bằng tìm kiếm / LLM / kiểm chứng GIẢ.

Phần kiểm chứng trích dẫn đang dùng BẢN TẠM `_kiem_chung_tam` (task G4 của Người Graph chưa có). Khi
citation_service.kiem_chung có thật, test `test_dung_citation_service_that_khi_da_co` bảo đảm facade
tự chuyển sang dùng nó.
"""
import pytest

from app.rag.types import LegalContextItem
from app.schemas.llm import KetQuaDieuKhoan, LLMClauseOutput
from app.services import ai_analysis as ai
from app.services import citation_service, rag_service
from app.services.llm_service import LLMUnavailableError


def _dieu(sid, article, score=0.7, method="vector", law="Bộ luật Lao động 2019"):
    extra = {"via_relation": "REFERENCES", "expanded_from": "id-25"} if method == "graph" else {}
    return LegalContextItem(source_id=sid, law=law, law_type="labor", article=article, title=None,
                            content=f"Nội dung {article}", retrieval_method=method, score=score, **extra)


_CTX = [_dieu("id-24", "Điều 24", 0.8, "graph"), _dieu("id-25", "Điều 25", 0.8)]


def _llm(status="ASSESSED", citations=("id-25",)):
    if status == "INSUFFICIENT_EVIDENCE":
        return LLMClauseOutput(assessment_status=status, reason="Không đủ căn cứ.")
    return LLMClauseOutput(assessment_status=status, risk_level="HIGH", is_violation=True, reason="Vượt 60 ngày.",
                           confidence=0.9, citations=[{"source_id": c} for c in citations])


@pytest.fixture
def gia(monkeypatch):
    st = {"ctx": list(_CTX), "llm": _llm(), "so_lan_llm": 0}

    def llm_gia(clause, ctx):
        st["so_lan_llm"] += 1
        if isinstance(st["llm"], Exception):
            raise st["llm"]
        return st["llm"]

    monkeypatch.setattr(ai.rag_service, "lay_legal_context", lambda clause, ct: st["ctx"])
    monkeypatch.setattr(ai.llm_service, "danh_gia_dieu_khoan", llm_gia)
    monkeypatch.setattr(ai, "RAG_MIN_SCORE", 0.0)
    monkeypatch.delattr(citation_service, "kiem_chung", raising=False)  # dùng bản tạm
    return st


# ---------- facade ----------


def test_ket_qua_hop_le_lay_ten_luat_tu_database_khong_tu_llm(gia):
    kq = ai.phan_tich_dieu_khoan("Thử việc 90 ngày.", "labor", clause_no=3)
    assert isinstance(kq, KetQuaDieuKhoan) and kq.clause_no == 3 and kq.risk_level == "HIGH"
    c = kq.citations[0]
    assert (c.legal_chunk_id, c.law, c.article, c.quote) == ("id-25", "Bộ luật Lao động 2019", "Điều 25", "Nội dung Điều 25")
    assert [d["chunk_id"] for d in kq.retrieval_debug] == ["id-24", "id-25"]


def test_bo_trich_dan_bia_va_trich_dan_trung(gia):
    gia["llm"] = _llm(citations=("id-25", "id-bia", "id-25", "id-24"))
    kq = ai.phan_tich_dieu_khoan("x", "labor")
    assert [c.legal_chunk_id for c in kq.citations] == ["id-25", "id-24"]


def test_chi_toan_trich_dan_bia_thi_chuyen_insufficient(gia):
    gia["llm"] = _llm(citations=("id-bia",))
    kq = ai.phan_tich_dieu_khoan("x", "labor")
    assert kq.assessment_status == "INSUFFICIENT_EVIDENCE"
    assert kq.risk_level is None and kq.is_violation is None and kq.confidence is None and kq.citations == []


def test_llm_noi_khong_du_can_cu(gia):
    gia["llm"] = _llm("INSUFFICIENT_EVIDENCE")
    kq = ai.phan_tich_dieu_khoan("x", "labor")
    assert kq.assessment_status == "INSUFFICIENT_EVIDENCE" and kq.reason == "Không đủ căn cứ."


def test_khong_tim_thay_dieu_nao_thi_khong_goi_llm(gia):
    gia["ctx"] = []
    kq = ai.phan_tich_dieu_khoan("x", "lease")
    assert kq.assessment_status == "INSUFFICIENT_EVIDENCE" and gia["so_lan_llm"] == 0


def test_diem_duoi_nguong_thi_khong_goi_llm(gia, monkeypatch):
    monkeypatch.setattr(ai, "RAG_MIN_SCORE", 0.85)
    kq = ai.phan_tich_dieu_khoan("x", "labor")
    assert kq.assessment_status == "INSUFFICIENT_EVIDENCE" and gia["so_lan_llm"] == 0
    assert kq.retrieval_debug  # vẫn ghi lại đã tìm được gì, để phân tích lỗi


def test_loi_llm_duoc_nem_ra_cho_backend(gia):
    gia["llm"] = LLMUnavailableError("timeout")
    with pytest.raises(LLMUnavailableError):
        ai.phan_tich_dieu_khoan("x", "labor")


def test_dung_citation_service_that_khi_da_co(gia, monkeypatch):
    goi = {}

    def kiem_chung_that(output, legal_context, *, clause, clause_no=None):
        goi["ok"] = True
        return KetQuaDieuKhoan(content=clause, assessment_status="INSUFFICIENT_EVIDENCE", reason="từ G4")

    monkeypatch.setattr(citation_service, "kiem_chung", kiem_chung_that, raising=False)
    assert ai.phan_tich_dieu_khoan("x", "labor").reason == "từ G4" and goi["ok"]


# ---------- rag_service ----------


def test_rag_service_tu_choi_loai_hop_dong_la():
    with pytest.raises(ValueError):
        rag_service.lay_legal_context("x", "housing")


def test_rag_service_doi_loai_hop_dong_sang_loai_luat_va_khoi_dong_1_lan(monkeypatch):
    goi = {"build": 0, "law_types": None}

    def build():
        goi["build"] += 1
        return "loaded"

    monkeypatch.setattr(rag_service, "_da_khoi_dong", False)
    monkeypatch.setattr(rag_service.vector_store, "build_index", build)
    monkeypatch.setattr(rag_service.vector_store, "_get_model", lambda: None)
    monkeypatch.setattr(rag_service, "hybrid_search", lambda clause, lt: goi.update(law_types=lt) or [])

    rag_service.lay_legal_context("x", "lease")
    rag_service.lay_legal_context("y", "labor")
    assert goi["build"] == 1  # nạp chỉ mục + model 1 lần, không nạp lại mỗi điều khoản
    assert goi["law_types"] == ["labor"]
