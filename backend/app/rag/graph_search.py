"""Truy vấn Neo4j bằng Cypher: từ một chunk_id, tìm các Điều liên quan qua quan hệ REFERENCES/PART_OF (giới hạn 1-hop)."""

from neo4j import GraphDatabase

from app.rag.config import NEO4J_URI, NEO4J_USER, NEO4J_PASSWORD, RAG_GRAPH_PER_NODE

driver = GraphDatabase.driver(NEO4J_URI, auth=(NEO4J_USER, NEO4J_PASSWORD))

CYPHER_TIM_LIEN_QUAN = """
MATCH (a:Article {chunk_id: $chunk_id})-[r:REFERENCES]-(lien_quan:Article)
RETURN lien_quan.chunk_id     AS chunk_id,
       lien_quan.article_number AS article_number,
       type(r)                AS loai_quan_he
LIMIT $gioi_han
"""

def tim_lien_quan(chunk_id: str, gioi_han: int = RAG_GRAPH_PER_NODE) -> list[dict]:
    with driver.session() as neo:
        records = neo.run(
            CYPHER_TIM_LIEN_QUAN,
            chunk_id=chunk_id,
            gioi_han=gioi_han,
        )
        return [record.data() for record in records]
