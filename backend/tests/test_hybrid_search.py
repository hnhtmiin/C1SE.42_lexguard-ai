"""Kiểm thử hybrid_search (task V2) bằng vector / graph / database GIẢ — không cần Docker.

Graph giả mô phỏng đúng hợp đồng giao diện GraphHit (rag/types.py) mà graph_search.tim_lien_quan() trả.
Khi Người Graph xong G1/C2, ghép graph thật ở M2 bằng tests/test_rag.py (integration).
"""
import logging

import pytest

from app.rag import hybrid_search as hs
from app.rag.types import LegalContextItem

# Kho giả: 9 Điều lao động + 1 Điều dân sự
_KHO = {
    f"id-{n}": {"law": "Bộ luật Lao động 2019", "law_type": "labor", "article_number": f"Điều {n}",
                "title": f"Tiêu đề {n}", "content": f"Nội dung Điều {n}"}
    for n in range(20, 29)
}
_KHO["id-474"] = {"law": "Bộ luật Dân sự 2015", "law_type": "civil", "article_number": "Điều 474",
                  "title": "Thời hạn thuê", "content": "..."}


@pytest.fixture
def gia(monkeypatch):
    """Cài vector / graph / DB giả. Trả về dict để từng test chỉnh kết quả và đếm số lần gọi."""
    st = {"vector": [], "graph": {}, "graph_loi": None, "so_lan_graph": 0}

    def search_gia(clause, k, law_type=None):
        return st["vector"][:k]

    def graph_gia(chunk_id, gioi_han):
        st["so_lan_graph"] += 1
        if st["graph_loi"]:
            raise st["graph_loi"]
        return st["graph"].get(chunk_id, [])[:gioi_han]

    monkeypatch.setattr(hs.vector_store, "search", search_gia)
    monkeypatch.setattr(hs, "_mo_rong_graph", graph_gia)
    monkeypatch.setattr(hs.legal_repository, "lay_dieu_theo_ids", lambda ids: {i: _KHO[i] for i in ids if i in _KHO})
    monkeypatch.setattr(hs, "RAG_VECTOR_TOP_K", 3)
    monkeypatch.setattr(hs, "RAG_GRAPH_PER_NODE", 2)
    monkeypatch.setattr(hs, "RAG_MAX_CONTEXT", 8)
    return st


def _ref(*ids):
    return [{"chunk_id": i, "article_number": _KHO[i]["article_number"], "loai_quan_he": "REFERENCES"} for i in ids]


# ---------- Ca 1: van an toàn ----------


def test_graph_loi_van_tra_ket_qua_vector_va_canh_bao(gia, caplog):
    gia["vector"] = [("id-25", 0.9), ("id-26", 0.8)]
    gia["graph_loi"] = ConnectionError("Neo4j tắt")
    with caplog.at_level(logging.WARNING):
        kq = hs.hybrid_search("thử việc", "labor")
    assert [d.article for d in kq] == ["Điều 25", "Điều 26"]
    assert all(d.retrieval_method == "vector" for d in kq)
    assert "chỉ dùng vector" in caplog.text
    assert gia["so_lan_graph"] == 1  # lỗi 1 lần thì không gọi tiếp (không chờ timeout nhiều lần)


def test_khong_dung_graph_thi_khong_goi_graph(gia):
    gia["vector"] = [("id-25", 0.9)]
    gia["graph"] = {"id-25": _ref("id-24")}
    kq = hs.hybrid_search("thử việc", "labor", dung_graph=False)
    assert [d.article for d in kq] == ["Điều 25"] and gia["so_lan_graph"] == 0


# ---------- Ca 2: graph đứng trước vector ----------


def test_graph_dung_truoc_vector_va_ghi_ro_nguon_goc(gia):
    gia["vector"] = [("id-25", 0.9), ("id-26", 0.8)]
    gia["graph"] = {"id-25": _ref("id-24")}
    kq = hs.hybrid_search("thử việc 90 ngày", "labor")
    assert [d.article for d in kq] == ["Điều 24", "Điều 25", "Điều 26"]
    g = kq[0]
    assert g.retrieval_method == "graph" and g.via_relation == "REFERENCES"
    assert g.expanded_from == "id-25" and g.score == pytest.approx(0.9)  # kế thừa điểm Điều gốc


# ---------- Ca 3: chặn trần ----------


def test_khong_bao_gio_vuot_rag_max_context(gia, monkeypatch):
    gia["vector"] = [("id-20", 0.9), ("id-21", 0.8), ("id-22", 0.7)]
    gia["graph"] = {"id-20": _ref("id-23", "id-24"), "id-21": _ref("id-25", "id-26"), "id-22": _ref("id-27", "id-28")}
    assert len(hs.hybrid_search("x", "labor")) == 8  # 3 vector + 6 graph = 9 > 8
    monkeypatch.setattr(hs, "RAG_MAX_CONTEXT", 4)
    kq = hs.hybrid_search("x", "labor")
    assert len(kq) == 4 and all(d.retrieval_method == "graph" for d in kq)  # cắt thì graph được giữ trước


# ---------- Ca 4: khử trùng ----------


def test_graph_mo_rong_ra_dieu_vector_da_co_thi_khong_trung(gia):
    gia["vector"] = [("id-25", 0.9), ("id-24", 0.8)]
    gia["graph"] = {"id-25": _ref("id-24"), "id-24": _ref("id-25", "id-23")}
    kq = hs.hybrid_search("x", "labor")
    ids = [d.source_id for d in kq]
    assert len(ids) == len(set(ids))
    assert {d.source_id: d.retrieval_method for d in kq} == {"id-23": "graph", "id-25": "vector", "id-24": "vector"}


# ---------- Các trường hợp phụ ----------


def test_dau_ra_dung_kieu_va_co_ten_luat(gia):
    gia["vector"] = [("id-25", 0.9)]
    kq = hs.hybrid_search("x", "labor")
    assert isinstance(kq[0], LegalContextItem) and kq[0].law == "Bộ luật Lao động 2019"


def test_ma_khong_con_trong_database_bi_bo_va_canh_bao(gia, caplog):
    gia["vector"] = [("id-25", 0.9), ("id-da-bi-xoa", 0.8)]
    with caplog.at_level(logging.WARNING):
        kq = hs.hybrid_search("x", "labor")
    assert [d.source_id for d in kq] == ["id-25"] and "build_graph" in caplog.text


def test_graph_tra_dieu_khac_luat_bi_loai(gia):
    gia["vector"] = [("id-25", 0.9)]
    gia["graph"] = {"id-25": [{"chunk_id": "id-474", "article_number": "Điều 474", "loai_quan_he": "REFERENCES"}]}
    assert [d.source_id for d in hs.hybrid_search("x", ["labor"])] == ["id-25"]


def test_khong_co_ket_qua_vector_thi_tra_rong(gia):
    assert hs.hybrid_search("x", "labor") == []


# ---------- Kiểm chính dữ liệu GIẢ của graph (để mock không "nói dối") ----------


def test_du_lieu_graph_gia_dung_hinh_dang_graph_hit():
    from app.rag.types import GraphHit

    for node in _ref("id-24", "id-21" if "id-21" in _KHO else "id-23"):
        assert set(node) == set(GraphHit.__annotations__)


def test_cho_thay_the_mock_goi_dung_ham_that_cua_graph(monkeypatch):
    """Test dùng mock thay _mo_rong_graph — test này bảo đảm _mo_rong_graph thật gọi đúng
    graph_search.tim_lien_quan(chunk_id, gioi_han) và trả nguyên kết quả."""
    from app.rag import graph_search

    goi = {}

    def tim_lien_quan_gia(chunk_id, gioi_han):
        goi["args"] = (chunk_id, gioi_han)
        return _ref("id-24")

    monkeypatch.setattr(graph_search, "tim_lien_quan", tim_lien_quan_gia)
    assert hs._mo_rong_graph("id-25", 2) == _ref("id-24") and goi["args"] == ("id-25", 2)


def test_thieu_thu_vien_neo4j_van_chay_bang_vector(monkeypatch, caplog):
    """Van an toàn phủ cả lỗi IMPORT graph_search (vd máy chưa cài neo4j)."""
    import sys

    import app.rag

    monkeypatch.setattr(hs.vector_store, "search", lambda clause, k, law_type=None: [("id-25", 0.9)])
    monkeypatch.setattr(hs.legal_repository, "lay_dieu_theo_ids", lambda ids: {i: _KHO[i] for i in ids if i in _KHO})
    monkeypatch.delattr(app.rag, "graph_search", raising=False)
    monkeypatch.setitem(sys.modules, "app.rag.graph_search", None)  # import → ImportError
    with caplog.at_level(logging.WARNING):
        kq = hs.hybrid_search("x", "labor")
    assert [d.source_id for d in kq] == ["id-25"] and "chỉ dùng vector" in caplog.text
