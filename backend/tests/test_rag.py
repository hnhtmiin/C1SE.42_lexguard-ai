"""Kiểm thử truy xuất luật: câu hỏi mẫu phải ra đúng Điều luật mong đợi.

Chạy từ thư mực backend/: python -m pytest tests/test_rag.py -v -s
(-s bắt buộc: thiếu nó thì ô nhập trên terminal không nhận chữ gõ)
"""
import sys
from pathlib import Path

import pytest

_BACKEND_DIR = Path(__file__).resolve().parents[2] / "backend"
if str(_BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(_BACKEND_DIR))

from sqlalchemy import text

from app.core.database import SessionLocal
from app.rag import vector_store
from app.rag.graph_search import driver, tim_lien_quan

# Nhập tay tại mỗi lần chạy — Enter rỗng = giữ giá trị mặc định (ví dụ của spec)
QUERY = input("Nghi vấn? [mặc định: thời gian thử việc 90 ngày] > ") or "thời gian thử việc 90 ngày"
VECTOR = input("Điều mong đợi trong top-3? [mặc định: Điều 25] > ") or "Điều 25"
GRAPH = input("Điều mong đợi từ graph? [mặc định: Điều 24] > ") or "Điều 24"


# Thử ping Neo4j (chạy "RETURN 1"): True = còn kết nối, False = chưa chạy
def _neo4j_ket_noi() -> bool:
    try:
        with driver.session() as neo:
            neo.run("RETURN 1").single()
        return True
    except Exception:
        return False


pytestmark = pytest.mark.skipif(
    not _neo4j_ket_noi(),
    reason="Neo4j chưa chạy — docker compose up -d trước đã",
)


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
    """Dựng index một lần, tìm top-3 cho QUERY, in ra để lấy kết quả cụ thể."""
    vector_store.build_index()
    kq = vector_store.search(QUERY, k=3)
    print("VECTOR top-3:")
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
    raise SystemExit(pytest.main([__file__, "-v", "-s"]))