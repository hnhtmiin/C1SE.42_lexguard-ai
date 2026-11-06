"""Dựng knowledge graph trong Neo4j: tạo node Article/Chapter/LegalDocument và quan hệ REFERENCES/PART_OF. Có đối chiếu PostgreSQL trước khi tạo quan hệ."""
import re
from neo4j import GraphDatabase

from app.core.database import SessionLocal
from app.models.legal import LegalChunk, LegalDocument
from app.rag.config import NEO4J_URI, NEO4J_USER, NEO4J_PASSWORD
from app.rag.entity_extractor import extract_entities

driver = GraphDatabase.driver(NEO4J_URI, auth=(NEO4J_USER, NEO4J_PASSWORD))

def lay_so_dieu(article_number: str) -> int:
    return int(re.search(r"\d+", article_number).group())

PATTERN_CHUONG = re.compile(r"Chương\s+([IVXLC]+)")

def so_la_ma(chapter: str) -> str:
    """'Chương III' → 'III' (spec GRAPHRAG 2.2). Không khớp thì giữ nguyên."""
    m = PATTERN_CHUONG.search(chapter)
    return m.group(1) if m else chapter

def build_graph() -> None:
    # ===== Bước 0: đọc PostgreSQL =====
    db = SessionLocal()
    try:
        documents = db.query(LegalDocument).all()
        chunks = db.query(LegalChunk).all()
    finally:
        db.close()

    # Map đối chiếu cho bước 3: {doc_id -> {article_no -> chunk_id}}
    so_dieu_to_chunk: dict[str, dict[int, str]] = {}
    for chunk in chunks:
        doc_key = str(chunk.legal_document_id)
        if doc_key not in so_dieu_to_chunk:
            so_dieu_to_chunk[doc_key] = {}
        so_dieu_to_chunk[doc_key][lay_so_dieu(chunk.article_number)] = str(chunk.id)

    # Tên luật theo doc_id — để phân biệt "của Bộ luật này" / tên đầy đủ với dẫn chiếu luật khác
    ten_luat_theo_doc = {str(d.id): d.title for d in documents}

    print(f"Đã đọc {len(chunks)} chunks, {len(documents)} legal_documents từ PostgreSQL")

 # ===== Bước 1: tạo node =====
    with _get_driver().session() as neo:
        # Nội dung/chương có thể đã đổi → dựng lại quan hệ từ đầu
        neo.run(
            "MATCH ()-[r]->() WHERE type(r) IN ['REFERENCES','PART_OF','CONTAINS'] DELETE r"
        ).consume()

        # Node LegalDocument (1 dòng)
        for doc in documents:
            neo.run(
                """
                MERGE (d:LegalDocument {doc_id: $doc_id})
                SET d.title    = $title,
                    d.law_type = $law_type,
                    d.version  = $version
                RETURN d.doc_id
                """,
                doc_id=str(doc.id),
                title=doc.title,
                law_type=doc.law_type.value if hasattr(doc.law_type, "value") else doc.law_type,
                version=doc.version,
            ).consume()
        print(f"Tạo {len(documents)} node :LegalDocument")

        # Node Article (45 dòng)
        for chunk in chunks:
            neo.run(
                """
                MERGE (a:Article {chunk_id: $chunk_id})
                SET a.doc_id         = $doc_id,
                    a.article_number = $article_number,
                    a.article_no     = $article_no,
                    a.title          = $title
                RETURN a.chunk_id
                """,
                chunk_id=str(chunk.id),
                doc_id=str(chunk.legal_document_id),
                article_number=chunk.article_number,
                article_no=lay_so_dieu(chunk.article_number),
                title=chunk.title,
            ).consume()
        print(f"Tạo {len(chunks)} node :Article")

        # ===== Bước 2: dọn node mồ côi (đã xoá khỏi PostgreSQL) =====
        neo.run(
            "MATCH (a:Article) WHERE NOT a.chunk_id IN $ids DETACH DELETE a",
            ids=[str(c.id) for c in chunks],
        ).consume()
        neo.run(
            "MATCH (d:LegalDocument) WHERE NOT d.doc_id IN $ids DETACH DELETE d",
            ids=[str(d.id) for d in documents],
        ).consume()

        # Chapter + PART_OF + CONTAINS (bước 2)
        so_chunk_co_chuong = 0
        for chunk in chunks:
            if not chunk.chapter:
                continue
            so_chunk_co_chuong += 1
            neo.run(
                """
                MERGE (c:Chapter {doc_id: $doc_id, number: $number})
                WITH c
                SET c.title = $title
                WITH c
                MATCH (a:Article {chunk_id: $chunk_id})
                MERGE (a)-[:PART_OF]->(c)
                WITH c
                MATCH (d:LegalDocument {doc_id: $doc_id})
                MERGE (d)-[:CONTAINS]->(c)
                """,
                doc_id=str(chunk.legal_document_id),
                number=so_la_ma(chunk.chapter),
                title=chunk.chapter,
                chunk_id=str(chunk.id),
            ).consume()
        print(f"Tạo PART_OF/CONTAINS cho {so_chunk_co_chuong} chunks (chapter không rỗng)")

        # Chapter không còn Điều nào → mồ côi
        neo.run(
            "MATCH (c:Chapter) WHERE NOT (:Article)-[:PART_OF]->(c) DETACH DELETE c"
        ).consume()

        # ===== Bước 3 — REFERENCES =====
        so_references_tao = 0
        so_khong_ton_tai = 0
        for chunk in chunks:
            so_noi = lay_so_dieu(chunk.article_number)
            doc_key = str(chunk.legal_document_id)
            doc_map = so_dieu_to_chunk.get(doc_key, {})
            numbers = extract_entities(chunk.content, so_noi, ten_luat=ten_luat_theo_doc.get(doc_key, ""))

            for so in numbers:
                dich_chunk_id = doc_map.get(so)
                if dich_chunk_id is None:
                    so_khong_ton_tai += 1
                    print(f"  Điều {so_noi} nhắc đến Điều {so} — không có trong kho, bỏ qua")
                    continue
                neo.run(
                    """
                    MATCH (nguon:Article {chunk_id: $nguon_id})
                    MATCH (dich:Article  {chunk_id: $dich_id})
                    MERGE (nguon)-[:REFERENCES]->(dich)
                    """,
                    nguon_id=str(chunk.id),
                    dich_id=dich_chunk_id,
                ).consume()
                so_references_tao += 1
                print(f"  Tạo: Điều {so_noi} → Điều {so}")
        print(f"Tạo {so_references_tao} quan hệ REFERENCES, {so_khong_ton_tai} lần bỏ qua (không trong kho)")

    # ===== Kiểm tra cuối: đếm node/quan hệ thật trong Neo4j =====
    with driver.session() as neo:
        so_article = neo.run("MATCH (a:Article) RETURN count(a)").single()["count(a)"]
        so_chapter = neo.run("MATCH (c:Chapter) RETURN count(c)").single()["count(c)"]
        so_doc = neo.run("MATCH (d:LegalDocument) RETURN count(d)").single()["count(d)"]
        so_part_of = neo.run("MATCH ()-[:PART_OF]->() RETURN count(*)").single()["count(*)"]
        so_contains = neo.run("MATCH ()-[:CONTAINS]->() RETURN count(*)").single()["count(*)"]
        so_references = neo.run("MATCH ()-[:REFERENCES]->() RETURN count(*)").single()["count(*)"]
    print(f"Neo4j: {so_doc} LegalDocument, {so_chapter} Chapter, {so_article} Article")
    print(f"Quan hệ: {so_contains} CONTAINS, {so_part_of} PART_OF, {so_references} REFERENCES")

if __name__ == "__main__":
    build_graph()
