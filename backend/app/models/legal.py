"""Bảng legal_documents, legal_chunks — nội dung gốc điều luật.
KHÔNG có cột vector/embedding ở đây: vector nằm trong FAISS (backend/data/*.faiss),
quan hệ dẫn chiếu nằm trong Neo4j (node Article). Cả hai liên kết ngược về
đây qua chunk_id = legal_chunks.id. Chi tiết: docs/thiet-ke/GRAPHRAG_SPEC.md mục 2.
"""
