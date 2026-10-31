"""Bài kiểm thử 1 (GRAPHRAG_SPEC.md mục 7): chất lượng embedding tiếng Việt.

Chạy tay, KHÔNG phải test tự động (pytest). Gõ từng câu trong bộ câu hỏi V4 vào
search(), kiểm tra Điều đáp án đúng có nằm trong top-K không, in bảng kết quả +
tỷ lệ đạt.

Cách chạy (đứng ở thư mục backend/, venv đã activate):
    python ..\\data\\scripts\\test_embedding.py

Muốn thử mô hình khác: sửa EMBEDDING_MODEL trong backend/.env rồi chạy lại
đúng lệnh trên — KHÔNG sửa gì trong file này.
"""
import json
import sys
import time
from pathlib import Path

_BAT_DAU = time.perf_counter()

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

_BACKEND_DIR = Path(__file__).resolve().parents[2] / "backend"
if str(_BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(_BACKEND_DIR))
import os  # noqa: E402

os.chdir(_BACKEND_DIR)

from app.core.database import SessionLocal  # noqa: E402
from app.models.legal import LegalChunk  # noqa: E402
from app.rag.config import EMBEDDING_MODEL  # noqa: E402
from app.rag.vector_store import build_index, search  # noqa: E402

_QUERIES_PATH = Path(__file__).resolve().parents[1] / "evaluation" / "labels" / "rag_queries_week1.json"
TOP_K = 3
# Bộ câu hỏi là điều khoản hợp đồng LAO ĐỘNG, nên mặc định chỉ tìm trong luật 'labor' — đúng như khi
# chạy thật (người dùng chọn loại hợp đồng 'labor' -> chỉ tìm luật 'labor'). Chạy thêm đối số "all"
# (python ..\data\scripts\test_embedding.py all) để tìm trong mọi bộ luật, không lọc.
LAW_TYPE = None if len(sys.argv) > 1 and sys.argv[1] == "all" else "labor"


def _tai_ban_do_chunk_id_sang_article_number() -> dict[str, str]:
    """Tra 1 lần toàn bộ legal_chunks, tránh việc mỗi câu hỏi lại query PostgreSQL riêng."""
    db = SessionLocal()
    try:
        return {str(c.id): c.article_number for c in db.query(LegalChunk).all()}
    finally:
        db.close()


def chay_bai_kiem_thu() -> None:
    with open(_QUERIES_PATH, "r", encoding="utf-8") as f:
        queries = json.load(f)

    print(f"Mo hinh dang dung (EMBEDDING_MODEL): {EMBEDDING_MODEL}")
    print(f"So cau hoi: {len(queries)}  |  k = {TOP_K}  |  loc loai luat: {LAW_TYPE or 'KHONG (tim trong moi bo luat)'}")
    t_index = time.perf_counter()
    trang_thai = build_index()
    cach_lam = "nap tu file .faiss/.pickle (khong tinh lai embedding)" if trang_thai == "loaded" else "tinh embedding moi + luu ra file"
    print(f"Chi muc FAISS: {cach_lam} - {time.perf_counter() - t_index:.2f} giay")

    chunk_id_to_article = _tai_ban_do_chunk_id_sang_article_number()

    dong_ket_qua = []
    so_dat = 0

    for q in queries:
        query_text = q["query"]
        expected = q["expected_article"]

        top_k = search(query_text, k=TOP_K, law_type=LAW_TYPE)
        articles_tim_duoc = [chunk_id_to_article.get(chunk_id, "?") for chunk_id, _ in top_k]

        hang = None
        for i, art in enumerate(articles_tim_duoc, start=1):
            if art == expected:
                hang = i
                break

        dat = hang is not None
        so_dat += int(dat)

        dong_ket_qua.append(
            {
                "query": query_text,
                "expected": expected,
                "dat": dat,
                "hang": hang,
                "tim_duoc": articles_tim_duoc,
            }
        )

    print()
    print("=" * 100)
    print(f"{'DAT?':<5} {'HANG':<5} {'DAP AN':<10} CAU HOI")
    print("=" * 100)
    for d in dong_ket_qua:
        dau = "OK" if d["dat"] else "X"
        hang_hien_thi = str(d["hang"]) if d["hang"] else "-"
        query_rut_gon = d["query"] if len(d["query"]) <= 65 else d["query"][:62] + "..."
        print(f"{dau:<5} {hang_hien_thi:<5} {d['expected']:<10} {query_rut_gon}")
        if not d["dat"]:
            print(f"      -> Top-{TOP_K} tra ve: {d['tim_duoc']}")

    print("=" * 100)
    tong = len(dong_ket_qua)
    ty_le = so_dat / tong * 100 if tong else 0.0
    print(f"KET QUA TONG: {so_dat}/{tong} dat top-{TOP_K}  ({ty_le:.1f}%)")

    print()
    cau_moc = "thời gian thử việc 90 ngày"
    ket_qua_moc = search(cau_moc, k=TOP_K, law_type=LAW_TYPE)
    articles_moc = [chunk_id_to_article.get(cid, "?") for cid, _ in ket_qua_moc]
    dat_moc = "Điều 25" in articles_moc
    print(f"Cau moc trong spec ('{cau_moc}') -> top-{TOP_K}: {articles_moc}  "
          f"({'DAT - co Dieu 25' if dat_moc else 'KHONG DAT - thieu Dieu 25'})")

    print()
    if ty_le < 70:
        print(f"=> Ty le {ty_le:.1f}% duoi nguong ~70% -> NEN doi EMBEDDING_MODEL trong .env va chay lai script nay.")
    else:
        print(f"=> Ty le {ty_le:.1f}% dat nguong ~70% tro len.")

    thoi_gian = time.perf_counter() - _BAT_DAU
    print(f"Thoi gian chay: {thoi_gian:.2f} giay")


if __name__ == "__main__":
    chay_bai_kiem_thu()
