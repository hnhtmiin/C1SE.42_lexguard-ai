"""Kiểm thử truy xuất luật: câu hỏi mẫu phải ra đúng Điều luật mong đợi (test tích hợp vector + graph).

Cần Docker (PostgreSQL + Neo4j) và đã chạy graph_builder → đánh dấu `integration`.
Chạy từ thư mục backend/:   python -m pytest tests/test_rag.py -m integration -v -s

Muốn thử câu hỏi khác: đặt biến môi trường trước khi chạy (không còn hỏi bằng input()), ví dụ PowerShell:
    $env:RAG_TEST_QUERY = "làm thêm giờ ngày thường"; $env:RAG_TEST_VECTOR = "Điều 98"
"""
import os
import sys
from pathlib import Path

import pytest

# Console Windows mặc định cp1252 → chạy với -s (như hướng dẫn) sẽ lỗi UnicodeEncodeError khi in "Điều".
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

_BACKEND_DIR = Path(__file__).resolve().parents[2] / "backend"
if str(_BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(_BACKEND_DIR))

from sqlalchemy import text

from app.core.database import SessionLocal
from app.rag import vector_store
from app.rag.graph_search import _get_driver, tim_lien_quan

# Đọc từ biến môi trường — rỗng thì dùng ví dụ của spec (GRAPHRAG_SPEC.md mục 7, Bài 1 và Bài 3).
# Trước đây dùng input() ngay khi import → `pytest tests` bị dừng với
# "OSError: reading from stdin while output is captured" (lỗi L7).
# Lưu ý: ví dụ trong spec (Điều 25 dẫn chiếu Điều 24) là GIẢ ĐỊNH — nội dung thật Điều 25 BLLĐ 2019 không
# nhắc Điều nào. Quan hệ thật trong kho: Điều 24 → Điều 21 (Điều 24 nằm trong top-3 vector của câu này).
QUERY = os.getenv("RAG_TEST_QUERY") or "thời gian thử việc 90 ngày"
VECTOR = os.getenv("RAG_TEST_VECTOR") or "Điều 24"
GRAPH = os.getenv("RAG_TEST_GRAPH") or "Điều 21"
# Chỉ tìm trong bộ luật này — đúng như khi chạy thật (hợp đồng lao động → luật 'labor').
LAW_TYPE = os.getenv("RAG_TEST_LAW_TYPE") or "labor"

pytestmark = pytest.mark.integration


# Thử ping Neo4j (chạy "RETURN 1"): True = còn kết nối, False = chưa chạy
def _neo4j_ket_noi() -> bool:
    try:
        with _get_driver().session() as neo:
            neo.run("RETURN 1").single()
        return True
    except Exception:
        return False


@pytest.fixture(scope="module", autouse=True)
# Kiểm Neo4j khi test thật sự chạy (không kiểm lúc nạp file) → `pytest -m "not integration"` không phải chờ kết nối
def _can_neo4j():
    if not _neo4j_ket_noi():
        pytest.skip("Neo4j chưa chạy — docker compose up -d trước đã")


@pytest.fixture(scope="module")
# Tra PostgreSQL 1 lần cho cả module: {chunk_id -> "Điều N"} để in tên Điều thay cho chuỗi id
def map_ten():
    """Tra bảng legal_chunks: {chunk_id: article_number} để in ra tên Điều."""
    db = SessionLocal()
    try:
        rows = db.execute(text("SELECT id::text, article_number FROM legal_chunks"))
        return {str(r[0]): r[1] for r in rows}
    finally:
        db.close()


@pytest.fixture(scope="module")
# Dựng index FAISS + chạy QUERY 1 lần, in top-3 ra terminal, trả về kết quả (cả 2 test dùng chung nên không dựng index 2 lần)
def kq_vector(map_ten):
    """Dựng index một lần, tìm top-3 cho QUERY trong bộ luật LAW_TYPE, in ra để lấy kết quả cụ thể."""
    vector_store.build_index()
    kq = vector_store.search(QUERY, k=3, law_type=LAW_TYPE)
    print(f"VECTOR top-3 ({LAW_TYPE}):")
    for chunk_id, score in kq:
        print(f"  {map_ten.get(chunk_id)}  {score:.4f}")
    return kq


# Test 1 (phần vector): kiểm tra VECTOR có trong top-3 không; đỏ thì nguyên nhân thường là chất lượng embedding
def test_vector_ra_dieu_mong(kq_vector, map_ten):
    """Phần vector: Điều mang tên VECTOR phải nằm trong top-3."""
    ten = {map_ten.get(c) for c, _ in kq_vector}
    assert VECTOR in ten, (
        f"Top-3 vector không có {VECTOR}: {sorted(ten)} "
        "→ vấn đề embedding, đổi EMBEDDING_MODEL trong .env (Bài 1)"
    )


# Test 2 (phần graph): lấy chunk của VECTOR trong top-3, chạy tim_lien_quan (mở rộng graph 1-hop) kiểm tra có GRAPH không; VECTOR không có trong top-3 thì skip (spec: "nếu quan hệ tồn tại")
def test_graph_ra_dieu_mong(kq_vector, map_ten):
    """Phần graph: nếu Điều mang tên VECTOR có trong top-3, mở rộng phải ra GRAPH."""
    chunk_id_vector = next(
        (c for c, _ in kq_vector if map_ten.get(c) == VECTOR), None
    )
    if chunk_id_vector is None:
        pytest.skip(f"{VECTOR} không trong top-3 vector — không có gì để mở rộng")

    ket_qua = tim_lien_quan(chunk_id_vector)
    print("GRAPH mở rộng:")
    for muc in ket_qua:
        print(f"  {muc['article_number']}  ← từ {VECTOR}")

    ten_lien_quan = {muc["article_number"] for muc in ket_qua}
    assert GRAPH in ten_lien_quan, (
        f"Graph không mở rộng ra {GRAPH} từ {VECTOR} "
        "→ kiểm tra cạnh REFERENCES trong Neo4j (B6)"
    )


if __name__ == "__main__":
    raise SystemExit(pytest.main([__file__, "-m", "integration", "-v", "-s"]))


# Test 3 (ghép thật): hybrid_search với FAISS + Neo4j + PostgreSQL thật — có Điều từ graph, không vượt trần
def test_hybrid_search_that_co_dieu_tu_graph(kq_vector):
    from app.rag.config import RAG_MAX_CONTEXT
    from app.rag.hybrid_search import hybrid_search

    ds = hybrid_search(QUERY, LAW_TYPE)
    for d in ds:
        print(f"  {d.article:<9} {d.retrieval_method:<6} {d.score:.3f}")
    assert 0 < len(ds) <= RAG_MAX_CONTEXT
    assert GRAPH in {d.article for d in ds if d.retrieval_method == "graph"}, (
        f"hybrid_search không có {GRAPH} từ graph → kiểm tra Neo4j đã chạy graph_builder chưa"
    )
