
"""Business logic for Admin Legal Corpus management."""

import logging
from math import ceil

from app.repositories.legal_repository import LegalRepository
from app.services.legal_corpus_persistence_service import (
    persist_legal_corpus,
)
from app.services.legal_corpus_sync_service import sync_legal_corpus

logger = logging.getLogger(__name__)


def get_summary(db):
    repository = LegalRepository(db)
    return repository.get_summary()


def get_documents(
    db,
    *,
    page: int = 1,
    page_size: int = 10,
    search: str | None = None,
    law_type: str | None = None,
):
    repository = LegalRepository(db)

    rows, total = repository.list_documents(
        page=page,
        page_size=page_size,
        search=search,
        law_type=law_type,
    )

    items = []

    for document, total_chunks in rows:
        items.append({
            "id": document.id,
            "title": document.title,
            "law_type": document.law_type.value,
            "version": document.version,
            "effective_date": document.effective_date,
            "source": document.source,
            "total_chunks": total_chunks,
        })

    return {
        "items": items,
        "page": page,
        "page_size": page_size,
        "total": total,
        "total_pages": ceil(total / page_size) if total else 0,
    }


def get_document_chunks(
    db,
    *,
    document_id,
    page: int = 1,
    page_size: int = 10,
    search: str | None = None,
):
    repository = LegalRepository(db)

    document = repository.get_document(document_id)

    if document is None:
        return None

    chunks, total = repository.list_chunks(
        document_id=document_id,
        page=page,
        page_size=page_size,
        search=search,
    )

    return {
        "items": [
            {
                "id": chunk.id,
                "legal_document_id": chunk.legal_document_id,
                "chapter": chunk.chapter,
                "article_number": chunk.article_number,
                "title": chunk.title,
                "content": chunk.content,
            }
            for chunk in chunks
        ],
        "page": page,
        "page_size": page_size,
        "total": total,
        "total_pages": ceil(total / page_size) if total else 0,
    }


def save_legal_document(
    db,
    document_data: dict,
    *,
    mode: str,
):
    """Save legal data to PostgreSQL, then synchronize RAG indexes.

    PostgreSQL is the source of truth.
    A synchronization failure must not undo a successful database commit.
    """

    # Step 1: Persist the legal corpus in PostgreSQL.
    try:
        counts = persist_legal_corpus(
            db,
            document_data,
            mode=mode,
        )

        db.commit()

    except Exception:
        db.rollback()
        raise

    # Step 2: Synchronize FAISS and Neo4j after PostgreSQL commit.
    try:
        sync_result = sync_legal_corpus()

    except Exception as exc:
        # Defensive fallback: the database has already been committed.
        logger.exception(
            "Unexpected legal corpus synchronization error."
        )

        sync_result = {
            "success": False,
            "status": "failed",
            "faiss": {
                "success": False,
                "status": "unknown",
                "error": str(exc),
            },
            "neo4j": {
                "success": False,
                "status": "unknown",
                "error": str(exc),
            },
        }

    # Step 3: Keep the save operation successful even if an index fails.
    return {
        "success": True,
        "mode": mode,
        "version": document_data["version"],
        **counts,
        "sync": sync_result,
    }
