
"""Read-only preview and comparison for Admin Legal Corpus."""

from datetime import date
from typing import Any

from sqlalchemy.orm import Session

from app.repositories.legal_repository import LegalRepository


def _article_map(
    articles: list[dict[str, Any]],
    *,
    source_name: str,
) -> dict[str, tuple[Any, ...]]:
    """Normalize articles and index them by their exact article number."""
    result: dict[str, tuple[Any, ...]] = {}

    for index, article in enumerate(articles, start=1):
        if not isinstance(article, dict):
            raise ValueError(
                f"{source_name}: article thu {index} phai la object."
            )

        article_number = str(article.get("article_number") or "").strip()
        if not article_number:
            raise ValueError(
                f"{source_name}: article thu {index} thieu article_number."
            )

        if article_number in result:
            raise ValueError(
                f"{source_name}: trung article_number {article_number}."
            )

        chapter = str(article.get("chapter") or "").strip() or None
        title = str(article.get("title") or "").strip() or None
        content = article.get("content")

        if not isinstance(content, str) or not content.strip():
            raise ValueError(
                f"Noi dung cua {article_number} khong duoc de trong."
            )

        result[article_number] = (
            chapter,
            article_number,
            title,
            content,
        )

    return result


def preview_legal_corpus(
    db: Session,
    *,
    filename: str,
    file_type: str,
    title: str,
    law_type: str,
    version: str,
    effective_date: date | None,
    source: str | None,
    articles: list[dict[str, Any]],
    warnings: list[str] | None = None,
) -> dict[str, Any]:
    """Build a read-only preview and compare by article_number.

    This function only reads PostgreSQL. It does not insert, update, delete,
    or commit any database records.
    """
    repository = LegalRepository(db)
    existing_document = repository.get_document_by_version(version)

    incoming = _article_map(articles, source_name="Du lieu moi")

    current: dict[str, tuple[Any, ...]] = {}

    if existing_document is not None:
        existing_chunks = repository.list_active_chunks(existing_document.id)

        for chunk in existing_chunks:
            article_number = str(chunk.article_number or "").strip()

            if not article_number:
                raise ValueError(
                    "Du lieu PostgreSQL co chunk thieu article_number."
                )

            if article_number in current:
                raise ValueError(
                    "Du lieu PostgreSQL co article_number bi trung: "
                    f"{article_number}."
                )

            current[article_number] = (
                chunk.chapter,
                article_number,
                chunk.title,
                chunk.content,
            )

    added_numbers = incoming.keys() - current.keys()
    deleted_numbers = current.keys() - incoming.keys()
    common_numbers = incoming.keys() & current.keys()

    updated_count = sum(
        incoming[number] != current[number]
        for number in common_numbers
    )
    unchanged_count = len(common_numbers) - updated_count

    normalized_articles = [
        {
            "chapter": values[0],
            "article_number": values[1],
            "title": values[2] or "",
            "content": values[3],
        }
        for values in incoming.values()
    ]

    return {
        "filename": filename,
        "file_type": file_type,
        "title": title,
        "law_type": law_type,
        "version": version,
        "effective_date": effective_date,
        "source": source,
        "total_articles": len(normalized_articles),
        "total_chunks": len(normalized_articles),
        "articles": normalized_articles,
        "warnings": list(warnings or []),
        "errors": [],
        "version_exists": existing_document is not None,
        "suggested_action": (
            "replace" if existing_document is not None else "add"
        ),
        "changes": {
            "them": len(added_numbers),
            "cap_nhat": updated_count,
            "khong_doi": unchanged_count,
            "xoa": len(deleted_numbers),
        },
    }
