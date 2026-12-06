
"""Persistence logic for Admin Legal Corpus.

PostgreSQL is the source of truth.
This module does not commit, rollback, open, or close the supplied session.
"""

from datetime import date
from typing import Any, Literal
from uuid import UUID, uuid4

from sqlalchemy import or_
from sqlalchemy.orm import Session

from app.models.analysis import AnalysisMessage, ClauseCitation
from app.models.legal import LawType, LegalChunk, LegalDocument
from app.rag.chunk_id import ma_dieu, ma_dieu_revision, ma_van_ban
from app.repositories.legal_repository import LegalRepository


class LegalCorpusConflictError(Exception):
    """Raised when the requested add/replace operation conflicts with DB state."""


def _normalize_articles(
    articles: list[dict[str, Any]],
) -> dict[str, tuple[Any, ...]]:
    incoming: dict[str, tuple[Any, ...]] = {}

    for index, article in enumerate(articles, start=1):
        if not isinstance(article, dict):
            raise ValueError(f"Dieu luat thu {index} phai la JSON object.")

        article_number = str(article.get("article_number") or "").strip()
        if not article_number:
            raise ValueError(f"Dieu luat thu {index} thieu article_number.")

        if article_number in incoming:
            raise ValueError(f"Trung so dieu luat: {article_number}.")

        chapter = str(article.get("chapter") or "").strip() or None
        article_title = str(article.get("title") or "").strip() or None
        content = article.get("content")

        if not isinstance(content, str) or not content.strip():
            raise ValueError(
                f"Noi dung cua {article_number} khong duoc de trong."
            )

        incoming[article_number] = (
            chapter,
            article_number,
            article_title,
            content,
        )

    return incoming


def _normalize_document_data(
    document_data: dict[str, Any],
) -> tuple[str, LawType, str, date | None, str | None, list[dict[str, Any]]]:
    if not isinstance(document_data, dict):
        raise ValueError("Du lieu van ban phap luat phai la JSON object.")

    required_fields = ("title", "law_type", "version", "articles")
    missing_fields = [
        field
        for field in required_fields
        if field not in document_data
        or document_data[field] is None
        or document_data[field] == ""
    ]
    if missing_fields:
        raise ValueError(
            f"Thieu truong bat buoc: {', '.join(missing_fields)}."
        )

    title = str(document_data["title"]).strip()
    version = str(document_data["version"]).strip()

    if not title or not version:
        raise ValueError("title va version khong duoc de trong.")

    try:
        law_type = LawType(str(document_data["law_type"]).strip())
    except ValueError as exc:
        raise ValueError(
            f"law_type khong hop le: {document_data['law_type']!r}."
        ) from exc

    effective_date_value = document_data.get("effective_date")
    if effective_date_value:
        try:
            effective_date = (
                effective_date_value
                if isinstance(effective_date_value, date)
                else date.fromisoformat(str(effective_date_value))
            )
        except (TypeError, ValueError) as exc:
            raise ValueError(
                "effective_date phai co dinh dang YYYY-MM-DD."
            ) from exc
    else:
        effective_date = None

    source_value = document_data.get("source")
    source = (
        str(source_value).strip() or None
        if source_value is not None
        else None
    )

    articles = document_data["articles"]
    if not isinstance(articles, list) or not articles:
        raise ValueError(
            "articles phai la danh sach co it nhat mot dieu luat."
        )

    return title, law_type, version, effective_date, source, articles


def _find_message_citation_chunk_ids(
    db: Session,
    chunk_ids: list[UUID],
) -> set[UUID]:
    if not chunk_ids:
        return set()

    conditions = [
        AnalysisMessage.citation_chunk_ids.contains([str(chunk_id)])
        for chunk_id in chunk_ids
    ]

    messages = (
        db.query(AnalysisMessage)
        .filter(or_(*conditions))
        .all()
    )

    referenced_ids: set[UUID] = set()

    for message in messages:
        for raw_id in message.citation_chunk_ids or []:
            try:
                parsed_id = UUID(str(raw_id))
            except (TypeError, ValueError, AttributeError):
                continue

            if parsed_id in chunk_ids:
                referenced_ids.add(parsed_id)

    return referenced_ids


def _find_protected_chunk_ids(
    db: Session,
    chunks: list[LegalChunk],
) -> set[UUID]:
    if not chunks:
        return set()

    chunk_ids = [chunk.id for chunk in chunks]

    clause_citations = (
        db.query(ClauseCitation)
        .filter(ClauseCitation.legal_chunk_id.in_(chunk_ids))
        .all()
    )

    clause_citation_ids = {
        citation.legal_chunk_id
        for citation in clause_citations
        if citation.legal_chunk_id is not None
    }

    message_citation_ids = _find_message_citation_chunk_ids(
        db,
        chunk_ids,
    )

    return clause_citation_ids | message_citation_ids


def _create_revision_chunk(
    db: Session,
    *,
    version: str,
    document_id: UUID,
    article_data: tuple[Any, ...],
) -> LegalChunk:
    """Create a new chunk ID without changing the legacy deterministic ID."""
    chapter, article_number, article_title, content = article_data

    candidate_id = ma_dieu_revision(
        version,
        article_number,
        content,
    )

    # A previous revision may already have used this deterministic ID.
    # Never reactivate a historical row because old citations may depend on
    # its historical title snapshot.
    if db.get(LegalChunk, candidate_id) is not None:
        candidate_id = uuid4()

    return LegalChunk(
        id=candidate_id,
        legal_document_id=document_id,
        chapter=chapter,
        article_number=article_number,
        title=article_title,
        content=content,
        is_active=True,
        law_title_snapshot=None,
    )



def _retire_chunk(
    chunk: LegalChunk,
    *,
    old_document_title: str,
) -> None:
    """Keep the old content and title available for historical citations."""
    chunk.is_active = False

    existing_snapshot = getattr(chunk, "law_title_snapshot", None)
    setattr(
        chunk,
        "law_title_snapshot",
        existing_snapshot or old_document_title,
    )



def persist_legal_corpus(
    db: Session,
    document_data: dict[str, Any],
    *,
    mode: Literal["add", "replace"] = "add",
) -> dict[str, int]:
    """Persist one legal document and its articles.

    Add:
        Rejects an existing version and creates deterministic UUIDv5 IDs.

    Replace:
        Compares only active chunks.
        Referenced changed/deleted chunks are retained as historical rows.
        Unreferenced changed chunks are updated in place.
        Unreferenced removed chunks are deleted.

    The caller owns the SQLAlchemy session and is responsible for
    commit/rollback.
    """
    if mode not in ("add", "replace"):
        raise ValueError("mode phai la 'add' hoac 'replace'.")

    (
        title,
        law_type,
        version,
        effective_date,
        source,
        articles,
    ) = _normalize_document_data(document_data)

    incoming = _normalize_articles(articles)
    repository = LegalRepository(db)

    existing_document = repository.get_document_by_version(version)

    if mode == "add" and existing_document is not None:
        raise LegalCorpusConflictError(
            f"Van ban phien ban {version} da ton tai. "
            "Hay su dung chuc nang thay the neu muon cap nhat."
        )

    if mode == "replace" and existing_document is None:
        raise LegalCorpusConflictError(
            f"Khong tim thay van ban phien ban {version} de thay the."
        )

    current_by_number: dict[str, LegalChunk] = {}

    if existing_document is not None:
        existing_chunks = repository.list_active_chunks(
            existing_document.id
        )

        for chunk in existing_chunks:
            article_number = str(chunk.article_number or "").strip()

            if not article_number:
                raise LegalCorpusConflictError(
                    "PostgreSQL co chunk thieu article_number; "
                    "khong the thay the an toan."
                )

            if article_number in current_by_number:
                raise LegalCorpusConflictError(
                    "PostgreSQL co nhieu chunk trung article_number "
                    "(cac chunk hien hanh): "
                    f"{article_number}. Can kiem tra du lieu truoc."
                )

            current_by_number[article_number] = chunk

    current_numbers = set(current_by_number)
    incoming_numbers = set(incoming)

    added_numbers = incoming_numbers - current_numbers
    removed_numbers = current_numbers - incoming_numbers
    common_numbers = incoming_numbers & current_numbers

    updated_numbers = {
        number
        for number in common_numbers
        if (
            current_by_number[number].chapter,
            current_by_number[number].article_number,
            current_by_number[number].title,
            current_by_number[number].content,
        ) != incoming[number]
    }

    unchanged_numbers = common_numbers - updated_numbers

    affected_numbers = removed_numbers | updated_numbers
    affected_chunks = [
        current_by_number[number]
        for number in sorted(affected_numbers)
    ]

    protected_ids = _find_protected_chunk_ids(db, affected_chunks)
    old_document_title = (
        existing_document.title if existing_document is not None else title
    )

    # All validation and citation checks have passed.
    # ORM mutations start only from this point.
    if existing_document is None:
        document_id = ma_van_ban(version)
        existing_document = LegalDocument(
            id=document_id,
            title=title,
            law_type=law_type,
            version=version,
            effective_date=effective_date,
            source=source,
        )
        db.add(existing_document)
    else:
        document_id = existing_document.id

    # Update metadata after preserving the old title on historical chunks.
    for number in sorted(updated_numbers):
        old_chunk = current_by_number[number]
        article_data = incoming[number]

        if old_chunk.id in protected_ids:
            _retire_chunk(
                old_chunk,
                old_document_title=old_document_title,
            )
            db.add(
                _create_revision_chunk(
                    db,
                    version=version,
                    document_id=document_id,
                    article_data=article_data,
                )
            )
        else:
            (
                old_chunk.chapter,
                old_chunk.article_number,
                old_chunk.title,
                old_chunk.content,
            ) = article_data

    for number in sorted(removed_numbers):
        old_chunk = current_by_number[number]

        if old_chunk.id in protected_ids:
            _retire_chunk(
                old_chunk,
                old_document_title=old_document_title,
            )
        else:
            db.delete(old_chunk)

    for number in sorted(added_numbers):
        article_data = incoming[number]
        base_id = ma_dieu(version, article_data[1])

        if db.get(LegalChunk, base_id) is None:
            chapter, article_number, article_title, content = article_data
            new_chunk = LegalChunk(
                id=base_id,
                legal_document_id=document_id,
                chapter=chapter,
                article_number=article_number,
                title=article_title,
                content=content,
                is_active=True,
                law_title_snapshot=None,
            )
        else:
            new_chunk = _create_revision_chunk(
                db,
                version=version,
                document_id=document_id,
                article_data=article_data,
            )

        db.add(new_chunk)

    if existing_document is not None:
        existing_document.title = title
        existing_document.law_type = law_type
        existing_document.version = version
        existing_document.effective_date = effective_date
        existing_document.source = source

    return {
        "them": len(added_numbers),
        "cap_nhat": len(updated_numbers),
        "khong_doi": len(unchanged_numbers),
        "xoa": len(removed_numbers),
    }
