"""Cấu hình GraphRAG: kết nối Neo4j, đường dẫn file FAISS, tên mô hình embedding, các ngưỡng (TOP_K, MAX_HOP, MAX_CONTEXT)."""
from app.core.config import settings

# ---------- Embedding + FAISS (dùng ở vector_store.py) ----------
EMBEDDING_MODEL = settings.EMBEDDING_MODEL
EMBEDDING_DIMENSION = settings.EMBEDDING_DIMENSION
FAISS_INDEX_PATH = settings.FAISS_INDEX_PATH

# ---------- Neo4j (dùng ở graph_builder.py, graph_search.py) ----------
NEO4J_URI = settings.NEO4J_URI
NEO4J_USER = settings.NEO4J_USER
NEO4J_PASSWORD = settings.NEO4J_PASSWORD

# ---------- Tham số Hybrid Search — xem GRAPHRAG_SPEC.md mục 5.1 ----------
RAG_VECTOR_TOP_K = settings.RAG_VECTOR_TOP_K
RAG_GRAPH_MAX_HOP = settings.RAG_GRAPH_MAX_HOP
RAG_GRAPH_PER_NODE = settings.RAG_GRAPH_PER_NODE
RAG_MAX_CONTEXT = settings.RAG_MAX_CONTEXT
RAG_MIN_SCORE = settings.RAG_MIN_SCORE

# ---------- Bộ lọc loại luật cho vector_store.search(law_type=...) ----------
# contract_type do NGƯỜI DÙNG chọn khi tải hợp đồng lên (bắt buộc — xem API_CONTRACT), không tự đoán
# từ nội dung điều khoản. Giá trị bên phải là law_type của legal_documents ('labor' | 'civil').
# Muốn cho hợp đồng lao động được dẫn thêm Bộ luật Dân sự thì thêm "civil" vào danh sách của "labor".
CONTRACT_TYPE_TO_LAW_TYPES = {
    "labor": ["labor"],
    "lease": ["civil", "housing"],
}
