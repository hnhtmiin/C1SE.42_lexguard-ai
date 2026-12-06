
"""Load a structured legal JSON file into PostgreSQL.

The persistence logic is shared with Admin Legal Corpus management.
Legacy documents with random IDs are cleaned up by this CLI only.

Usage:
    cd backend
    python ../data/scripts/load_laws.py
    python ../data/scripts/load_laws.py ../data/laws/ten_file_khac.json
"""

import os
import sys
from pathlib import Path

# Ensure UTF-8 output on Windows consoles.
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

# This script is located outside backend/.
# Add backend/ to sys.path so that package "app" can be imported.
_BACKEND_DIR = Path(__file__).resolve().parents[2] / "backend"

if str(_BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(_BACKEND_DIR))

# Ensure the backend .env file is loaded regardless of the caller's cwd.
os.chdir(_BACKEND_DIR)

import json  # noqa: E402

from app.core.database import SessionLocal  # noqa: E402
from app.models.legal import LegalDocument  # noqa: E402
from app.rag.chunk_id import ma_van_ban  # noqa: E402
from app.services.legal_corpus_persistence_service import (
    persist_legal_corpus,
)


def load_laws(json_path: Path) -> dict[str, int]:
    """Load one legal JSON file and return persistence statistics."""

    with open(json_path, "r", encoding="utf-8") as file:
        data = json.load(file)

    version = data["version"]
    document_id = ma_van_ban(version)

    db = SessionLocal()

    try:
        # Legacy migration:
        # Remove old documents that have the same version but random IDs.
        # This cleanup is intentionally kept in the CLI and is not performed
        # by the shared persistence service.
        old_count = (
            db.query(LegalDocument)
            .filter(
                LegalDocument.version == version,
                LegalDocument.id != document_id,
            )
            .delete(synchronize_session=False)
        )

        if old_count:
            print(
                f"Chuyen doi chunk_id: da xoa {old_count} legal_documents "
                f"co ID ngau nhien (version='{version}')."
            )

            # Use deterministic document ID to choose Add or Replace.
            existing_document = (
                db.query(LegalDocument)
                .filter(LegalDocument.id == document_id)
                .one_or_none()
            )

            mode = "replace" if existing_document is not None else "add"

            # Replace removes chunks absent from JSON, preserving CLI behavior.
            result = persist_legal_corpus(
                db,
                data,
                mode=mode,
            )
        db.commit()

        total_articles = len(data["articles"])

        print(
            f"{data['title']} ({version}): "
            f"them {result['them']}, "
            f"cap nhat {result['cap_nhat']}, "
            f"khong doi {result['khong_doi']}, "
            f"xoa {result['xoa']} "
            f"-- tong {total_articles} dieu"
        )

        return result

    except Exception:
        db.rollback()
        raise

    finally:
        db.close()


if __name__ == "__main__":
    if len(sys.argv) > 1:
        target = Path(sys.argv[1]).resolve()
    else:
        target = (
            Path(__file__).resolve().parents[1]
            / "laws"
            / "labor_code_2019.json"
        )

    load_laws(target)
