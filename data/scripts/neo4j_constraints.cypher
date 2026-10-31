// Đảm bảo mã chunk_id của mỗi node Article là duy nhất, không bị trùng lặp.
CREATE CONSTRAINT article_chunk_id IF NOT EXISTS
FOR (a:Article) REQUIRE a.chunk_id IS UNIQUE;

// Đảm bảo mã doc_id của mỗi node LegalDocument là duy nhất, không bị trùng lặp.
CREATE CONSTRAINT doc_id IF NOT EXISTS
FOR (d:LegalDocument) REQUIRE d.doc_id IS UNIQUE;

// Tạo chỉ mục (index) cho cặp thuộc tính doc_id và article_no của node Article để tối ưu tốc độ tìm kiếm.
CREATE INDEX article_number_idx IF NOT EXISTS
FOR (a:Article) ON (a.doc_id, a.article_no);