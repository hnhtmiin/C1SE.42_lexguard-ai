"""FAISS: tạo embedding bằng sentence-transformers, dựng chỉ mục, lưu/đọc file .faiss + .pickle, tìm top-K theo ngữ nghĩa.

Bản tối giản tuần 1: dựng chỉ mục TRONG BỘ NHỚ mỗi lần chạy (gọi build_index()),
CHƯA lưu ra file .faiss / nạp lại từ file — phần đó để tuần 2.
"""
import numpy as np
import faiss
import torch
from sentence_transformers import SentenceTransformer

from app.core.database import SessionLocal
from app.models.legal import LegalChunk
from app.rag.config import EMBEDDING_MODEL

_device = "cuda" if torch.cuda.is_available() else "cpu"
_model = SentenceTransformer(EMBEDDING_MODEL, device=_device)
_index: faiss.IndexFlatIP | None = None
_chunk_ids: list[str] = []


def build_index() -> None:
    """Đọc toàn bộ legal_chunks từ PostgreSQL, tạo embedding, dựng chỉ mục FAISS trong bộ nhớ."""
    global _index, _chunk_ids

    db = SessionLocal()
    try:
        chunks = db.query(LegalChunk).all()
    finally:
        db.close()

    _chunk_ids = [str(chunk.id) for chunk in chunks]
    contents = [chunk.content for chunk in chunks]

    vectors = _model.encode(contents, normalize_embeddings=True)
    vectors = np.asarray(vectors, dtype="float32")

    dimension = vectors.shape[1]
    _index = faiss.IndexFlatIP(dimension)
    _index.add(vectors)


def search(query: str, k: int = 3) -> list[tuple[str, float]]:
    """Tìm k Điều luật gần nghĩa nhất với query. Trả về [(chunk_id, score), ...], score giảm dần."""
    if _index is None:
        raise RuntimeError("Chưa gọi build_index() — chỉ mục FAISS chưa được dựng.")

    query_vector = _model.encode([query], normalize_embeddings=True)
    query_vector = np.asarray(query_vector, dtype="float32")

    scores, indices = _index.search(query_vector, k)

    results = []
    for idx, score in zip(indices[0], scores[0]):
        if idx == -1:
            continue
        results.append((_chunk_ids[idx], float(score)))
    return results
