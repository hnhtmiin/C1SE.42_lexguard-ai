"""Truy vấn PostgreSQL: legal_documents, legal_chunks — lấy/lưu nội dung gốc điều luật.

Hai nhóm:
  - LegalRepository: đếm / phân trang / tìm kiếm cho trang quản trị (admin_legal_service).
  - lay_dieu_theo_ids(): tra content theo chunk_id khi hybrid_search.py đã có danh sách kết quả (task V1).
KHÔNG tìm kiếm theo vector ở đây — việc đó thuộc rag/vector_store.py (FAISS) và
rag/graph_search.py (Neo4j).
"""
import uuid
from collections.abc import Iterable
from typing import TypedDict
from uuid import UUID
import uuid
from collections.abc import Iterable
from typing import TypedDict

from sqlalchemy import func, or_
from sqlalchemy.orm import Session

from app.core.database import SessionLocal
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

    def get_document_by_version(
        self,
        version: str,
    ) -> LegalDocument | None:
        """Find one legal document by version.

        Raise an error if duplicate versions exist.
        """

        documents = (
            self.db.query(LegalDocument)
            .filter(LegalDocument.version == version)
            .order_by(LegalDocument.id.asc())
            .limit(2)
            .all()
        )

        if len(documents) > 1:
            raise ValueError(
                f"Phát hiện nhiều văn bản cùng phiên bản {version}. "
                "Cần kiểm tra dữ liệu PostgreSQL trước khi tiếp tục."
            )

        return documents[0] if documents else None

    
    def list_active_chunks(self, document_id: UUID) -> list[LegalChunk]:
        """Get only current chunks, excluding historical revisions."""
        return (
            self.db.query(LegalChunk)
            .filter(
                LegalChunk.legal_document_id == document_id,
                LegalChunk.is_active.is_(True),
            )
            .order_by(
                LegalChunk.article_number.asc(),
                LegalChunk.id.asc(),
            )
            .all()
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


class DieuLuat(TypedDict):
    """Nội dung gốc một Điều + bộ luật chứa nó — đủ để dựng LegalContextItem và clause_citations."""

    law: str  # tên bộ luật, vd "Bộ luật Lao động 2019"
    law_type: str  # 'labor' | 'civil'
    article_number: str  # "Điều 25"
    title: str | None
    content: str


def _loc_ma_hop_le(ids: Iterable[str]) -> list[uuid.UUID]:
    """Bỏ chuỗi không phải UUID (vd mã giả, mã rỗng) thay vì để PostgreSQL báo lỗi; giữ thứ tự, bỏ trùng."""
    hop_le: list[uuid.UUID] = []
    for s in ids:
        try:
            u = uuid.UUID(str(s))
        except (ValueError, AttributeError, TypeError):
            continue
        if u not in hop_le:
            hop_le.append(u)
    return hop_le


def lay_dieu_theo_ids(ids: Iterable[str]) -> dict[str, DieuLuat]:
    """Lấy nội dung các Điều theo danh sách chunk_id — 1 truy vấn cho cả danh sách.

    Trả về {chunk_id: DieuLuat}. Mã không tồn tại trong DB (vd FAISS/Neo4j chưa dựng lại sau khi nạp
    luật) đơn giản là không có trong kết quả — người gọi tự bỏ qua.
    """
    ma = _loc_ma_hop_le(ids)
    if not ma:
        return {}

    db = SessionLocal()
    try:
        rows = (
            db.query(LegalChunk, LegalDocument)
            .join(LegalDocument, LegalChunk.legal_document_id == LegalDocument.id)
            .filter(LegalChunk.id.in_(ma))
            .all()
        )
    finally:
        db.close()

    return {
        str(chunk.id): DieuLuat(
            law=chunk.law_title_snapshot or doc.title,
            law_type=doc.law_type.value,
            article_number=chunk.article_number,
            title=chunk.title,
            content=chunk.content,
        )
        for chunk, doc in rows
    }
