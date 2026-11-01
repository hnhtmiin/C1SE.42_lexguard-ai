"""Truy vấn PostgreSQL: legal_documents, legal_chunks — lấy/lưu nội dung gốc điều luật.
KHÔNG tìm kiếm theo vector ở đây — việc đó thuộc rag/vector_store.py (FAISS) và
rag/graph_search.py (Neo4j). Repository này chỉ đọc/ghi bảng, và tra content
theo chunk_id khi hybrid_search.py đã có danh sách kết quả cần lấy nội dung.
"""
import uuid
from collections.abc import Iterable
from typing import TypedDict

from app.core.database import SessionLocal
from app.models.legal import LegalChunk, LegalDocument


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
            law=doc.title,
            law_type=doc.law_type.value,
            article_number=chunk.article_number,
            title=chunk.title,
            content=chunk.content,
        )
        for chunk, doc in rows
    }
