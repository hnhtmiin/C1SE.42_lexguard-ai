"""Test cho app/rag/graph_search.py (B6).

Chạy từ thư mục backend/:
    .venv/bin/python -m pytest tests/test_graph_search.py -v
"""
import sys
from pathlib import Path

import pytest

_BACKEND_DIR = Path(__file__).resolve().parents[2] / "backend"
if str(_BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(_BACKEND_DIR))

from app.rag.graph_search import _get_driver, tim_lien_quan

CHUNK_ID_NHA_MAO = "00000000-0000-0000-0000-00000000dead"


def _neo4j_ket_noi() -> bool:
    try:
        with _get_driver().session() as neo:
            neo.run("RETURN 1").single()
        return True
    except Exception:
        return False


pytestmark = pytest.mark.integration


@pytest.fixture(scope="module", autouse=True)
def _can_neo4j():
    """Kiểm Neo4j khi test thật sự chạy (không kiểm lúc nạp file) → `pytest -m "not integration"` không phải chờ kết nối."""
    if not _neo4j_ket_noi():
        pytest.skip("Neo4j chưa chạy — docker compose up -d trước đã")


@pytest.fixture(scope="module")
def chunk_id_co_quan_he():
    """Trả về chunk_id thật có REFERENCES, hoặc skip nếu chưa có dữ liệu."""
    with _get_driver().session() as neo:
        record = neo.run(
            """
            MATCH (a:Article)-[:REFERENCES]-(b:Article)
            RETURN a.chunk_id
            LIMIT 1
            """
        ).single()
    if record is None:
        pytest.skip("Neo4j chưa có quan hệ REFERENCES — chạy graph_builder trước")
    return record["a.chunk_id"]

def test_co_quan_he_tra_dung_cau_truc(chunk_id_co_quan_he):
    kq = tim_lien_quan(chunk_id_co_quan_he)
    assert kq != []
    for muc in kq:
        assert set(muc.keys()) == {"chunk_id", "article_number", "loai_quan_he"}
        assert muc["loai_quan_he"] == "REFERENCES"


def test_khong_co_quan_he_trau_rong_va_khong_loi():
    assert tim_lien_quan(CHUNK_ID_NHA_MAO) == []


def test_khong_vuot_quoa_gioi_han(chunk_id_co_quan_he):
    assert len(tim_lien_quan(chunk_id_co_quan_he, gioi_han=1)) <= 1


if __name__ == "__main__":
    import pytest

    raise SystemExit(pytest.main([__file__, "-v"]))