
"""Database queries for legal documents and legal chunks."""

from uuid import UUID

from sqlalchemy import func, or_
from sqlalchemy.orm import Session

from app.models.legal import LegalChunk, LegalDocument


class LegalRepository:
    def __init__(self, db: Session):
        self.db = db

    def get_summary(self):
        """Get total legal documents and legal chunks."""

        total_documents = (
            self.db.query(func.count(LegalDocument.id)).scalar() or 0
        )

        total_chunks = (
            self.db.query(func.count(LegalChunk.id)).scalar() or 0
        )

        labor_documents = (
            self.db.query(func.count(LegalDocument.id))
            .filter(LegalDocument.law_type == "labor")
            .scalar()
            or 0
        )

        civil_documents = (
            self.db.query(func.count(LegalDocument.id))
            .filter(LegalDocument.law_type == "civil")
            .scalar()
            or 0
        )

        return {
            "total_documents": total_documents,
            "total_chunks": total_chunks,
            "labor_documents": labor_documents,
            "civil_documents": civil_documents,
        }

    def list_documents(
        self,
        *,
        page: int,
        page_size: int,
        search: str | None = None,
        law_type: str | None = None,
    ):
        """Get paginated legal documents with their chunk counts."""

        chunk_counts = (
            self.db.query(
                LegalChunk.legal_document_id.label("document_id"),
                func.count(LegalChunk.id).label("total_chunks"),
            )
            .group_by(LegalChunk.legal_document_id)
            .subquery()
        )

        query = (
            self.db.query(
                LegalDocument,
                func.coalesce(chunk_counts.c.total_chunks, 0).label(
                    "total_chunks"
                ),
            )
            .outerjoin(
                chunk_counts,
                LegalDocument.id == chunk_counts.c.document_id,
            )
        )

        if search and search.strip():
            keyword = f"%{search.strip()}%"

            matching_chunk_documents = (
                self.db.query(LegalChunk.legal_document_id)
                .filter(LegalChunk.content.ilike(keyword))
            )

            query = query.filter(
                or_(
                    LegalDocument.title.ilike(keyword),
                    LegalDocument.source.ilike(keyword),
                    LegalDocument.id.in_(matching_chunk_documents),
                )
            )

        if law_type:
            query = query.filter(LegalDocument.law_type == law_type)

        total = query.count()

        rows = (
            query.order_by(LegalDocument.title.asc())
            .offset((page - 1) * page_size)
            .limit(page_size)
            .all()
        )

        return rows, total

    def get_document(self, document_id: UUID) -> LegalDocument | None:
        """Get one legal document by ID."""

        return (
            self.db.query(LegalDocument)
            .filter(LegalDocument.id == document_id)
            .first()
        )

    def list_chunks(
        self,
        *,
        document_id: UUID,
        page: int,
        page_size: int,
        search: str | None = None,
    ):
        """Get paginated legal chunks belonging to a document."""

        query = self.db.query(LegalChunk).filter(
            LegalChunk.legal_document_id == document_id
        )

        if search and search.strip():
            keyword = f"%{search.strip()}%"

            query = query.filter(
                or_(
                    LegalChunk.article_number.ilike(keyword),
                    LegalChunk.chapter.ilike(keyword),
                    LegalChunk.title.ilike(keyword),
                    LegalChunk.content.ilike(keyword),
                )
            )

        total = query.count()

        items = (
            query.order_by(
                LegalChunk.article_number.asc(),
                LegalChunk.id.asc(),
            )
            .offset((page - 1) * page_size)
            .limit(page_size)
            .all()
        )

        return items, total
