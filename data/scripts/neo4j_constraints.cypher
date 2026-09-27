CREATE CONSTRAINT article_chunk_id IF NOT EXISTS
FOR (a:Article) REQUIRE a.chunk_id IS UNIQUE;

CREATE CONSTRAINT doc_id IF NOT EXISTS
FOR (d:LegalDocument) REQUIRE d.doc_id IS UNIQUE;

CREATE INDEX article_number_idx IF NOT EXISTS
FOR (a:Article) ON (a.doc_id, a.article_no);
