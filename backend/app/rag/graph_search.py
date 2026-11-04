"""Truy vấn Neo4j bằng Cypher: từ một chunk_id, tìm các Điều liên quan qua quan hệ REFERENCES/PART_OF (giới hạn 1-hop)."""
import atexit

from neo4j import GraphDatabase

from app.rag.config import NEO4J_URI, NEO4J_USER, NEO4J_PASSWORD, RAG_GRAPH_PER_NODE

_driver = None


def _get_driver():
    """Tạo driver ở lần dùng đầu (không mở kết nối lúc import) — giống vector_store._get_model()."""
    global _driver
    if _driver is None:
        _driver = GraphDatabase.driver(NEO4J_URI, auth=(NEO4J_USER, NEO4J_PASSWORD))
    return _driver


def close_driver() -> None:
    global _driver
    if _driver is not None:
        _driver.close()
        _driver = None


atexit.register(close_driver)

CYPHER_TIM_LIEN_QUAN = """
MATCH (a:Article {chunk_id: $chunk_id})-[r:REFERENCES]-(lien_quan:Article)
RETURN lien_quan.chunk_id     AS chunk_id,
       lien_quan.article_number AS article_number,
       type(r)                AS loai_quan_he
LIMIT $gioi_han
"""

def tim_lien_quan(chunk_id: str, gioi_han: int = RAG_GRAPH_PER_NODE) -> list[dict]:
    with _get_driver().session() as neo:
        records = neo.run(
            CYPHER_TIM_LIEN_QUAN,
            chunk_id=chunk_id,
            gioi_han=gioi_han,
        )
        return [record.data() for record in records]
