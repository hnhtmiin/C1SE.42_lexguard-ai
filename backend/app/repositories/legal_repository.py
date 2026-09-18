"""Truy vấn PostgreSQL: legal_documents, legal_chunks — lấy/lưu nội dung gốc điều luật.
KHÔNG tìm kiếm theo vector ở đây — việc đó thuộc rag/vector_store.py (FAISS) và
rag/graph_search.py (Neo4j). Repository này chỉ đọc/ghi bảng, và tra content
theo chunk_id khi hybrid_search.py đã có danh sách kết quả cần lấy nội dung.
"""
