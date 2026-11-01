"""Đọc file JSON luật đã có cấu trúc (data/laws/*.json) và nạp vào PostgreSQL
(legal_documents + legal_chunks). Chạy lại nhiều lần KHÔNG nhân đôi dữ liệu (idempotent).

chunk_id TẤT ĐỊNH (task C1): mã mỗi Điều = uuid5(số hiệu luật | số Điều) — xem app/rag/chunk_id.py.
Nạp lại thì CẬP NHẬT Điều đã có (giữ nguyên mã), THÊM Điều mới, chỉ XOÁ Điều không còn trong JSON.
→ FAISS chỉ dựng lại khi nội dung đổi; Neo4j và nhãn đánh giá không bị trỏ vào mã chết.

Cách chạy:
    cd backend
    venv\\Scripts\\activate
    python ..\\data\\scripts\\load_laws.py                          (mặc định: labor_code_2019.json)
    python ..\\data\\scripts\\load_laws.py ..\\data\\laws\\ten_file_khac.json
"""
import os
import sys
from datetime import date
from pathlib import Path

# Console Windows mặc định dùng bảng mã cp1252, không in được tiếng Việt có dấu
# (từng gặp lỗi y hệt với alembic.ini) -> ép stdout sang UTF-8 trước khi in gì cả.
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

# Script này nằm NGOÀI thư mục backend/, nhưng cần import package "app" ở trong đó.
# Nếu chạy trực tiếp mà không xử lý, Python sẽ báo "ModuleNotFoundError: No module named 'app'"
# (giống lỗi đã gặp với lệnh `alembic` trước đây) — nên tự thêm backend/ vào sys.path.
_BACKEND_DIR = Path(__file__).resolve().parents[2] / "backend"
if str(_BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(_BACKEND_DIR))

# app.core.config đọc file ".env" theo ĐƯỜNG DẪN TƯƠNG ĐỐI với thư mục đang đứng (cwd).
# Nếu script được chạy từ thư mục khác backend/, sẽ không tìm thấy .env -> lỗi thiếu DATABASE_URL.
# Chủ động đổi cwd về backend/ để luôn tìm đúng .env, bất kể gọi script từ đâu.
os.chdir(_BACKEND_DIR)

import json  # noqa: E402  (import sau khi đã chỉnh sys.path, để chắc chắn "app" import được)

from sqlalchemy.dialects.postgresql import insert  # noqa: E402

from app.core.database import SessionLocal  # noqa: E402
from app.models.legal import LawType, LegalChunk, LegalDocument  # noqa: E402
from app.rag.chunk_id import ma_dieu, ma_van_ban, phan_loai_thay_doi  # noqa: E402


def load_laws(json_path: Path) -> dict[str, int]:
    """Nạp 1 file luật. Trả về số Điều {them, cap_nhat, khong_doi, xoa} để in và để kiểm tra."""
    with open(json_path, "r", encoding="utf-8") as f:
        data = json.load(f)

    version = data["version"]
    doc_id = ma_van_ban(version)

    so_dieu = [art["article_number"] for art in data["articles"]]
    trung = sorted({x for x in so_dieu if so_dieu.count(x) > 1})
    if trung:
        raise ValueError(f"{json_path.name}: article_number bị trùng {trung} — chunk_id sẽ đè lên nhau")

    # Dữ liệu mới từ JSON: {chunk_id: (chapter, article_number, title, content)}
    moi = {
        str(ma_dieu(version, art["article_number"])): (
            art.get("chapter"), art["article_number"], art.get("title"), art["content"]
        )
        for art in data["articles"]
    }

    db = SessionLocal()
    try:
        # --- Chuyển đổi 1 lần: bản ghi cũ cùng version nhưng mang mã NGẪU NHIÊN (trước C1) → xoá ---
        # CASCADE xoá luôn chunk con; clause_citations.legal_chunk_id là ON DELETE SET NULL nên không chặn.
        so_cu = (
            db.query(LegalDocument)
            .filter(LegalDocument.version == version, LegalDocument.id != doc_id)
            .delete(synchronize_session=False)
        )
        if so_cu:
            print(f"Chuyển sang chunk_id tất định: xoá {so_cu} legal_documents mang mã ngẫu nhiên cũ (version='{version}').")

        # --- Upsert bộ luật (mã cố định) ---
        thong_tin_luat = dict(
            title=data["title"],
            law_type=LawType(data["law_type"]),
            version=version,
            effective_date=date.fromisoformat(data["effective_date"]) if data.get("effective_date") else None,
            source=data.get("source"),
        )
        db.execute(
            insert(LegalDocument)
            .values(id=doc_id, **thong_tin_luat)
            .on_conflict_do_update(index_elements=[LegalDocument.id], set_=thong_tin_luat)
        )

        # --- So với các Điều đang có của bộ luật này ---
        hien_co = {
            str(c.id): (c.chapter, c.article_number, c.title, c.content)
            for c in db.query(LegalChunk).filter(LegalChunk.legal_document_id == doc_id)
        }
        them, cap_nhat, khong_doi, xoa = phan_loai_thay_doi(hien_co, moi)

        # --- Upsert chỉ những Điều thêm mới / có thay đổi ---
        for chunk_id in them + cap_nhat:
            chapter, article_number, title, content = moi[chunk_id]
            cot = dict(chapter=chapter, article_number=article_number, title=title, content=content)
            db.execute(
                insert(LegalChunk)
                .values(id=chunk_id, legal_document_id=doc_id, **cot)
                .on_conflict_do_update(index_elements=[LegalChunk.id], set_=cot)
            )

        # --- Xoá Điều không còn trong JSON ---
        if xoa:
            db.query(LegalChunk).filter(LegalChunk.id.in_(xoa)).delete(synchronize_session=False)

        db.commit()
        ket_qua = {"them": len(them), "cap_nhat": len(cap_nhat), "khong_doi": len(khong_doi), "xoa": len(xoa)}
        print(
            f"{data['title']} ({version}): thêm {ket_qua['them']}, cập nhật {ket_qua['cap_nhat']}, "
            f"không đổi {ket_qua['khong_doi']}, xoá {ket_qua['xoa']} — tổng {len(moi)} Điều"
        )
        return ket_qua

    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


if __name__ == "__main__":
    if len(sys.argv) > 1:
        target = Path(sys.argv[1]).resolve()
    else:
        target = Path(__file__).resolve().parents[1] / "laws" / "labor_code_2019.json"
    load_laws(target)
