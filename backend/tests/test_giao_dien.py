"""Kiểm thử hợp đồng giao diện (task C0): app/rag/types.py và app/schemas/llm.py.

Mục đích: nếu một bên (Vector / Graph / LLM) đổi hình dạng dữ liệu mà không cập nhật hợp đồng chung,
test ở đây đỏ ngay — không đợi tới buổi ghép mới phát hiện. Không cần Docker, không cần model.
"""
import re
from typing import get_args

import faiss
import numpy as np
import pytest
from pydantic import ValidationError

from app.models.analysis import AssessmentStatus as AssessmentStatusDB
from app.models.analysis import RiskLevel as RiskLevelDB
from app.models.legal import LawType as LawTypeDB
from app.rag import graph_search
from app.rag import vector_store as vs
from app.rag.types import GraphHit, LawType, LegalContextItem
from app.schemas.llm import (
    AssessmentStatus,
    DieuKhoan,
    KetQuaDieuKhoan,
    LLMClauseOutput,
    RiskLevel,
    TrichDanDaKiemChung,
)

# ---------- Khớp với database và với code thật của hai bên ----------


def test_literal_khop_enum_database():
    """Schema không import models (tránh kéo DB) nên phải tự giữ đồng bộ với enum — test này canh việc đó."""
    assert set(get_args(AssessmentStatus)) == {e.value for e in AssessmentStatusDB}
    assert set(get_args(RiskLevel)) == {e.value for e in RiskLevelDB}
    assert set(get_args(LawType)) == {e.value for e in LawTypeDB}


def test_cypher_cua_graph_search_tra_dung_khoa_graph_hit():
    """tim_lien_quan() trả record.data() — các khoá chính là tên sau 'AS' trong câu Cypher."""
    khoa_cypher = set(re.findall(r"\bAS\s+(\w+)", graph_search.CYPHER_TIM_LIEN_QUAN))
    assert khoa_cypher == set(GraphHit.__annotations__)


class _ModelGia:
    def __init__(self, vector):
        self._vector = vector

    def encode(self, texts, normalize_embeddings=True):
        return np.array([self._vector])


def test_vector_store_search_tra_dung_kieu_vector_hit(monkeypatch):
    """VectorHit = (chunk_id: str, score: float)."""
    vectors = np.eye(3, dtype=np.float32)
    index = faiss.IndexFlatIP(3)
    index.add(vectors)
    monkeypatch.setattr(vs, "_index", index)
    monkeypatch.setattr(vs, "_chunk_ids", ["id-1", "id-2", "id-3"])
    monkeypatch.setattr(vs, "_law_types", ["labor", "civil", "labor"])
    monkeypatch.setattr(vs, "_get_model", lambda: _ModelGia(vectors[0]))

    for ket_qua in (vs.search("x", k=2), vs.search("x", k=2, law_type="labor")):
        assert ket_qua
        for muc in ket_qua:
            assert isinstance(muc, tuple) and len(muc) == 2
            assert isinstance(muc[0], str) and isinstance(muc[1], float)


# ---------- LegalContextItem ----------

_DIEU_VECTOR = dict(
    source_id="id-25", law="Bộ luật Lao động 2019", law_type="labor", article="Điều 25",
    title="Thời gian thử việc", content="...", retrieval_method="vector", score=0.71,
)


def test_legal_context_vector_hop_le():
    assert LegalContextItem(**_DIEU_VECTOR).article == "Điều 25"


def test_legal_context_graph_phai_co_nguon_goc():
    graph = {**_DIEU_VECTOR, "source_id": "id-24", "article": "Điều 24", "retrieval_method": "graph"}
    with pytest.raises(ValidationError):
        LegalContextItem(**graph)  # thiếu via_relation, expanded_from
    ok = LegalContextItem(**graph, via_relation="REFERENCES", expanded_from="id-25")
    assert ok.expanded_from == "id-25"


def test_legal_context_vector_khong_duoc_co_nguon_goc_graph():
    with pytest.raises(ValidationError):
        LegalContextItem(**_DIEU_VECTOR, via_relation="REFERENCES")


def test_legal_context_tu_choi_loai_luat_la_va_truong_thua():
    with pytest.raises(ValidationError):
        LegalContextItem(**{**_DIEU_VECTOR, "law_type": "housing"})
    with pytest.raises(ValidationError):
        LegalContextItem(**_DIEU_VECTOR, truong_la=1)


# ---------- LLMClauseOutput (Phụ lục A.1) ----------

_LLM_ASSESSED = {
    "assessment_status": "ASSESSED", "risk_level": "HIGH", "is_violation": True,
    "reason": "Thử việc 90 ngày vượt mức 60 ngày.", "confidence": 0.86,
    "citations": [{"source_id": "id-25"}],
}
_LLM_INSUFFICIENT = {
    "assessment_status": "INSUFFICIENT_EVIDENCE", "risk_level": None, "is_violation": None,
    "reason": "Không có Điều luật phù hợp.", "confidence": None, "citations": [],
}


def test_llm_output_dung_khuon_phu_luc_a1():
    assert LLMClauseOutput.model_validate(_LLM_ASSESSED).citations[0].source_id == "id-25"
    assert LLMClauseOutput.model_validate(_LLM_INSUFFICIENT).risk_level is None


def test_llm_output_doc_thang_tu_chuoi_json():
    import json

    assert LLMClauseOutput.model_validate_json(json.dumps(_LLM_ASSESSED)).risk_level == "HIGH"


@pytest.mark.parametrize(
    "sua",
    [
        {"risk_level": "CRITICAL"},  # mức rủi ro không có
        {"confidence": 1.5},  # ngoài [0, 1]
        {"assessment_status": "OK"},  # trạng thái không có
        {"risk_level": None},  # ASSESSED thiếu risk_level
        {"tu_ghi_ten_luat": "Điều 25 BLLĐ"},  # LLM tự thêm trường → từ chối
    ],
)
def test_llm_output_sai_khuon_bi_tu_choi(sua):
    with pytest.raises(ValidationError):
        LLMClauseOutput.model_validate({**_LLM_ASSESSED, **sua})


def test_llm_output_insufficient_khong_duoc_co_danh_gia_hay_trich_dan():
    with pytest.raises(ValidationError):
        LLMClauseOutput.model_validate({**_LLM_INSUFFICIENT, "risk_level": "LOW"})
    with pytest.raises(ValidationError):
        LLMClauseOutput.model_validate({**_LLM_INSUFFICIENT, "citations": [{"source_id": "id-25"}]})


# ---------- KetQuaDieuKhoan (giao backend) ----------

_TRICH_DAN = TrichDanDaKiemChung(legal_chunk_id="id-25", law="Bộ luật Lao động 2019", article="Điều 25", quote="...")


def test_ket_qua_assessed_hop_le():
    kq = KetQuaDieuKhoan(
        clause_no=3, content="Thời gian thử việc 90 ngày.", assessment_status="ASSESSED",
        risk_level="HIGH", is_violation=True, reason="...", confidence=0.86, citations=[_TRICH_DAN],
    )
    assert kq.citations[0].article == "Điều 25"


def test_ket_qua_assessed_ma_khong_con_trich_dan_bi_tu_choi():
    """Phụ lục A.5 bước 4: hết trích dẫn hợp lệ thì phải chuyển INSUFFICIENT_EVIDENCE."""
    with pytest.raises(ValidationError):
        KetQuaDieuKhoan(
            content="...", assessment_status="ASSESSED", risk_level="HIGH",
            is_violation=True, reason="...", confidence=0.9, citations=[],
        )


def test_ket_qua_insufficient_hop_le():
    kq = KetQuaDieuKhoan(content="...", assessment_status="INSUFFICIENT_EVIDENCE", reason="Không đủ căn cứ.")
    assert kq.citations == [] and kq.risk_level is None


# ---------- DieuKhoan ----------


def test_dieu_khoan_khong_duoc_rong():
    assert DieuKhoan(clause_no=1, content="Bên A ...").clause_no == 1
    assert DieuKhoan(content="Không đánh số").clause_no is None
    with pytest.raises(ValidationError):
        DieuKhoan(clause_no=1, content="")
