"""Đọc file JSON luật đã có cấu trúc (data/laws/*.json) và nạp vào PostgreSQL
(legal_documents + legal_chunks). Chạy lại nhiều lần KHÔNG nhân đôi dữ liệu —
tự xoá bản ghi cũ cùng `version` trước khi nạp lại (idempotent).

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

from app.core.database import SessionLocal  # noqa: E402
from app.models.legal import LawType, LegalChunk, LegalDocument  # noqa: E402


def load_laws(json_path: Path) -> None:
    with open(json_path, "r", encoding="utf-8") as f:
        data = json.load(f)

    db = SessionLocal()
    try:
        # --- Idempotent: xoá bản ghi cũ CÙNG version trước khi nạp lại ---
        # ON DELETE CASCADE trên legal_chunks.legal_document_id sẽ tự xoá hết
        # chunk con khi document cha bị xoá — không cần tự tay xoá chunk trước.
        so_xoa = (
            db.query(LegalDocument)
            .filter(LegalDocument.version == data["version"])
            .delete(synchronize_session=False)
        )
        if so_xoa:
            print(f"Đã xoá {so_xoa} legal_documents cũ (version='{data['version']}'), cascade xoá chunks con.")

        # --- Tạo 1 row legal_documents ---
        document = LegalDocument(
            title=data["title"],
            law_type=LawType(data["law_type"]),
            version=data.get("version"),
            effective_date=date.fromisoformat(data["effective_date"]) if data.get("effective_date") else None,
            source=data.get("source"),
        )
        db.add(document)
        db.flush()  # chưa commit, nhưng đã có document.id để gán cho các chunk bên dưới

        # --- Tạo N row legal_chunks, map thẳng từ mảng "articles" ---
        for art in data["articles"]:
            chunk = LegalChunk(
                legal_document_id=document.id,
                chapter=art.get("chapter"),
                article_number=art["article_number"],
                title=art.get("title"),
                content=art["content"],
            )
            db.add(chunk)

        db.commit()
        print(f"Đã nạp: 1 legal_documents + {len(data['articles'])} legal_chunks (document_id={document.id})")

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
