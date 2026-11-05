
"""Business logic for Admin Legal Corpus management."""

from math import ceil

from app.repositories.legal_repository import LegalRepository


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
