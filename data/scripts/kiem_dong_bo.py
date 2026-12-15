"""Kiểm đồng bộ 3 kho: PostgreSQL ↔ chỉ mục FAISS ↔ Neo4j.

So tập chunk_id giữa 3 nơi, in số thiếu/thừa ở từng nơi + thông tin môi trường (model của mỗi máy,
phiên bản thư viện, có CUDA không, kết nối PostgreSQL/Neo4j). Thoát mã 1 nếu có lệch.

Chạy từ backend/:  python ../data/scripts/kiem_dong_bo.py
Hoặc tự động cuối pipeline:  python -m app.rag.build_graph
"""
import os
import sys
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

# Giống load_laws.py: script nằm ngoài backend/ → tự thêm backend/ vào sys.path và chạy tại backend/
# để tìm đúng .env, bất kể gọi từ thư mục nào.
_BACKEND_DIR = Path(__file__).resolve().parents[2] / "backend"
if str(_BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(_BACKEND_DIR))
os.chdir(_BACKEND_DIR)

from importlib import metadata  # noqa: E402

from app.core.database import SessionLocal  # noqa: E402
from app.models.legal import LegalChunk  # noqa: E402
from app.rag import vector_store  # noqa: E402
from app.rag.config import EMBEDDING_MODEL  # noqa: E402
from app.rag.graph_search import _get_driver  # noqa: E402

_CYPHER_CHUNK_IDS = "MATCH (a:Article) RETURN a.chunk_id AS chunk_id"


def _chunk_ids_postgres() -> set[str]:
    db = SessionLocal()
    try:
        return {
            str(x)
            for (x,) in db.query(LegalChunk.id)
            .filter(LegalChunk.is_active.is_(True))
            .filter(LegalChunk.is_substantive.is_(True))
            .all()
        }
    finally:
        db.close()


def _chunk_ids_faiss() -> set[str]:
    vector_store.build_index()  # nạp file cũ hoặc dựng mới; cập nhật vector_store._chunk_ids
    return set(vector_store._chunk_ids)


def _chunk_ids_neo4j() -> set[str]:
    with _get_driver().session() as neo:
        return {r["chunk_id"] for r in neo.run(_CYPHER_CHUNK_IDS)}


def _in_moi_truong() -> None:
    print("— Môi trường —")
    print(f"  EMBEDDING_MODEL : {EMBEDDING_MODEL}")
    for ten in ("torch", "transformers", "sentence-transformers"):
        try:
            print(f"  {ten:<16}: {metadata.version(ten)}")
        except metadata.PackageNotFoundError:
            print(f"  {ten:<16}: (chưa cài)")
    try:
        # Tên gói khác nhau giữa máy CPU (faiss-cpu) và máy GPU (faiss-gpu-cuvs) → đọc thẳng từ module.
        import faiss

        print(f"  {'faiss':<16}: {getattr(faiss, '__version__', '?')}")
    except ImportError:
        print(f"  {'faiss':<16}: (chưa cài)")
    try:
        import torch

        print(f"  CUDA            : {'có' if torch.cuda.is_available() else 'không'}")
    except ImportError:
        print("  CUDA            : không (thiếu torch)")


def _bao(ten: str, thua: set[str]) -> bool:
    """In 1 dòng nếu có lệch. Trả True nếu có lệch."""
    if not thua:
        return False
    mau = ", ".join(sorted(thua)[:5])
    print(f"  ! {ten}: {len(thua)} ({mau}{', ...' if len(thua) > 5 else ''})")
    return True


def kiem_dong_bo() -> int:
    print("=== Kiểm đồng bộ 3 kho: PostgreSQL ↔ FAISS ↔ Neo4j ===")
    _in_moi_truong()

    try:
        pg = _chunk_ids_postgres()
    except Exception as loi:
        print(f"\n! Không kết nối được PostgreSQL: {loi}")
        return 1
    try:
        faiss_ids = _chunk_ids_faiss()
    except Exception as loi:
        print(f"\n! Không dựng/nạp được chỉ mục FAISS: {loi}")
        return 1
    try:
        neo = _chunk_ids_neo4j()
    except Exception as loi:
        print(f"\n! Không kết nối được Neo4j: {loi}")
        return 1

    print(f"\n— Số Điều — PostgreSQL: {len(pg)} | FAISS: {len(faiss_ids)} | Neo4j: {len(neo)}")

    lech = False
    for ten, thua in (
        ("FAISS thiếu so với PostgreSQL", pg - faiss_ids),
        ("FAISS thừa so với PostgreSQL", faiss_ids - pg),
        ("Neo4j thiếu so với PostgreSQL", pg - neo),
        ("Neo4j thừa so với PostgreSQL", neo - pg),
    ):
        lech = _bao(ten, thua) or lech

    if lech:
        print("❌ CÓ LỆCH — chạy lại `python -m app.rag.build_graph` để đồng bộ.")
        return 1
    print("✅ 0 lệch — 3 kho khớp nhau.")
    return 0


if __name__ == "__main__":
    sys.exit(kiem_dong_bo())
