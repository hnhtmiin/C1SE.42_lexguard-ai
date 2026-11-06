"""Nạp kho luật → dựng chỉ mục FAISS → dựng Neo4j → kiểm đồng bộ 3 kho, bằng MỘT lệnh.

Chạy từ backend/:  python -m app.rag.build_graph
"""
import sys
from pathlib import Path

from app.rag import graph_builder, vector_store

_GOC_REPO = Path(__file__).resolve().parents[3]
_SCRIPTS_DIR = _GOC_REPO / "data" / "scripts"
_LAWS_DIR = _GOC_REPO / "data" / "laws"

# load_laws.py và kiem_dong_bo.py nằm ngoài package app (data/scripts/) → thêm vào sys.path để import.
sys.path.insert(0, str(_SCRIPTS_DIR))

from load_laws import load_laws  # noqa: E402
from kiem_dong_bo import kiem_dong_bo  # noqa: E402


def main() -> int:
    for json_path in sorted(_LAWS_DIR.glob("*.json")):
        load_laws(json_path)

    print(f"FAISS: {vector_store.build_index()}")   # "built" (tính embedding mới) hoặc "loaded" (dùng file cũ)
    graph_builder.build_graph()

    return kiem_dong_bo()


if __name__ == "__main__":
    sys.exit(main())
