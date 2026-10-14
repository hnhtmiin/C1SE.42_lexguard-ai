# Thư mục chứa file chỉ mục FAISS — do build_index() trong app/rag/vector_store.py tự tạo
# faiss.index.faiss  — vector
# faiss.index.pickle — metadata: danh sách chunk_id, loại luật của từng vector (cho bộ lọc law_type),
#                      tên model embedding, "dấu vân tay" dữ liệu luật
# KHÔNG commit hai file này lên Git (đã chặn trong .gitignore)
#
# Hai file tự được dựng lại khi: đổi EMBEDDING_MODEL, hoặc dữ liệu legal_chunks thay đổi
# (nạp lại luật bằng load_laws.py làm chunk_id đổi). Muốn ép dựng lại: xoá cả hai file,
# hoặc gọi build_index(force=True).
