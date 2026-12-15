
"""Build the Neo4j knowledge graph from active PostgreSQL legal chunks."""

import re
from typing import Any

from app.core.database import SessionLocal
from app.models.legal import LegalChunk, LegalDocument
from app.rag.entity_extractor import extract_entities
from app.rag.graph_search import _get_driver


def lay_so_dieu(article_number: str) -> int:
    """Extract the integer part of an article number."""
    match = re.search(r"\d+", article_number)
    if not match:
        raise ValueError(f"Invalid article_number: {article_number!r}")
    return int(match.group())


def _so_dieu_tham_chieu(article_number: str) -> int | None:
    """
    Return a reference number only when the article number is unambiguous.

    Examples:
        '2'       -> 2
        'Điều 2'  -> 2
        '2a'      -> None
        '2b'      -> None
    """
    match = re.fullmatch(
        r"\s*(?:Điều\s*)?(\d+)\s*",
        article_number,
        flags=re.IGNORECASE,
    )
    return int(match.group(1)) if match else None


PATTERN_CHUONG = re.compile(r"Chương\s+([IVXLC]+)", re.IGNORECASE)


def so_la_ma(chapter: str) -> str:
    """Extract the Roman numeral from a chapter title."""
    match = PATTERN_CHUONG.search(chapter)
    return match.group(1) if match else chapter


def _build_graph_transaction(
    tx: Any,
    documents: list[dict[str, Any]],
    chunks: list[dict[str, Any]],
    so_dieu_to_chunk: dict[str, dict[int, str]],
    ten_luat_theo_doc: dict[str, str],
) -> dict[str, int]:
    """Rebuild the graph atomically inside one Neo4j transaction."""

    # Remove old relationships first. If any later operation fails,
    # Neo4j rolls back these deletions together with the rest.
    tx.run(
        """
        MATCH ()-[r]->()
        WHERE type(r) IN ['REFERENCES', 'PART_OF', 'CONTAINS']
        DELETE r
        """
    ).consume()

    # Create/update LegalDocument nodes.
    for doc in documents:
        tx.run(
            """
            MERGE (d:LegalDocument {doc_id: $doc_id})
            SET d.title = $title,
                d.law_type = $law_type,
                d.version = $version,
                d.document_code = $document_code,
                d.document_type = $document_type,
                d.issuing_body = $issuing_body,
                d.effective_from = $effective_from,
                d.effective_to = $effective_to,
                d.status = $status,
                d.amended_by = $amended_by,
                d.replaced_by = $replaced_by,
                d.source_url = $source_url
            """,
            **doc,
        ).consume()

    # Create/update Article nodes.
    for chunk in chunks:
        tx.run(
            """
            MERGE (a:Article {chunk_id: $chunk_id})
            SET a.doc_id = $doc_id,
                a.article_number = $article_number,
                a.article_no = $article_no,
                a.title = $title,
                a.document_code = $document_code,
                a.effective_from = $effective_from,
                a.effective_to = $effective_to,
                a.status = $status,
                a.is_substantive = $is_substantive
            """,
            chunk_id=chunk["chunk_id"],
            doc_id=chunk["doc_id"],
            article_number=chunk["article_number"],
            article_no=chunk["article_no"],
            title=chunk["title"],
            document_code=chunk["document_code"],
            effective_from=chunk["effective_from"],
            effective_to=chunk["effective_to"],
            status=chunk["status"],
            is_substantive=chunk["is_substantive"],
        ).consume()

    # Remove Article nodes that no longer exist in active PostgreSQL data.
    tx.run(
        """
        MATCH (a:Article)
        WHERE NOT a.chunk_id IN $ids
        DETACH DELETE a
        """,
        ids=[chunk["chunk_id"] for chunk in chunks],
    ).consume()

    # Remove LegalDocument nodes that no longer exist in PostgreSQL.
    tx.run(
        """
        MATCH (d:LegalDocument)
        WHERE NOT d.doc_id IN $ids
        DETACH DELETE d
        """,
        ids=[doc["doc_id"] for doc in documents],
    ).consume()

    # Rebuild Chapter nodes and their relationships.
    so_chunk_co_chuong = 0

    for chunk in chunks:
        chapter = chunk["chapter"]
        if not chapter:
            continue

        so_chunk_co_chuong += 1

        tx.run(
            """
            MERGE (c:Chapter {doc_id: $doc_id, number: $number})
            SET c.title = $title
            WITH c
            MATCH (a:Article {chunk_id: $chunk_id})
            MERGE (a)-[:PART_OF]->(c)
            WITH c
            MATCH (d:LegalDocument {doc_id: $doc_id})
            MERGE (d)-[:CONTAINS]->(c)
            """,
            doc_id=chunk["doc_id"],
            number=so_la_ma(chapter),
            title=chapter,
            chunk_id=chunk["chunk_id"],
        ).consume()

    # Remove chapters that no longer contain active articles.
    tx.run(
        """
        MATCH (c:Chapter)
        WHERE NOT (:Article)-[:PART_OF]->(c)
        DETACH DELETE c
        """
    ).consume()

    # Rebuild REFERENCES using only active chunks.
    so_references_tao = 0
    so_khong_ton_tai = 0

    for chunk in chunks:
        so_noi = chunk["article_no"]
        doc_key = chunk["doc_id"]
        doc_map = so_dieu_to_chunk.get(doc_key, {})

        numbers = extract_entities(
            chunk["content"],
            so_noi,
            ten_luat=ten_luat_theo_doc.get(doc_key, ""),
        )

        for so in numbers:
            dich_chunk_id = doc_map.get(so)

            if dich_chunk_id is None:
                so_khong_ton_tai += 1
                continue

            tx.run(
                """
                MATCH (nguon:Article {chunk_id: $nguon_id})
                MATCH (dich:Article {chunk_id: $dich_id})
                MERGE (nguon)-[:REFERENCES]->(dich)
                """,
                nguon_id=chunk["chunk_id"],
                dich_id=dich_chunk_id,
            ).consume()

            so_references_tao += 1

    return {
        "documents": len(documents),
        "articles": len(chunks),
        "chapters": so_chunk_co_chuong,
        "references": so_references_tao,
        "missing_references": so_khong_ton_tai,
    }


def build_graph() -> dict[str, Any]:
    """Build the Neo4j graph from current active legal chunks."""

    db = SessionLocal()

    try:
        documents_db = db.query(LegalDocument).all()

        chunks_db = (
            db.query(LegalChunk)
            .filter(LegalChunk.is_active.is_(True))
            .filter(LegalChunk.is_substantive.is_(True))
            .all()
        )

        # Convert ORM objects to plain data before closing the DB session.
        documents = [
            {
                "doc_id": str(doc.id),
                "title": doc.title,
                "law_type": (
                    doc.law_type.value
                    if hasattr(doc.law_type, "value")
                    else doc.law_type
                ),
                "version": doc.version,
                "document_code": doc.document_code,
                "document_type": doc.document_type,
                "issuing_body": doc.issuing_body,
                "effective_from": (
                    doc.effective_from.isoformat() if doc.effective_from else None
                ),
                "effective_to": (
                    doc.effective_to.isoformat() if doc.effective_to else None
                ),
                "status": doc.status,
                "amended_by": doc.amended_by,
                "replaced_by": doc.replaced_by,
                "source_url": doc.source_url,
            }
            for doc in documents_db
        ]

        doc_meta = {d["doc_id"]: d for d in documents}

        chunks = [
            {
                "chunk_id": str(chunk.id),
                "doc_id": str(chunk.legal_document_id),
                "article_number": chunk.article_number,
                "article_no": lay_so_dieu(chunk.article_number),
                "title": chunk.title,
                "content": chunk.content,
                "chapter": chunk.chapter,
                "is_substantive": bool(chunk.is_substantive),
                "document_code": doc_meta[str(chunk.legal_document_id)]["document_code"],
                "effective_from": doc_meta[str(chunk.legal_document_id)]["effective_from"],
                "effective_to": doc_meta[str(chunk.legal_document_id)]["effective_to"],
                "status": doc_meta[str(chunk.legal_document_id)]["status"],
            }
            for chunk in chunks_db
        ]

    finally:
        db.close()

    # Build an unambiguous map for integer article references.
    # Suffixed article numbers such as 2a and 2b are not mapped to 2.
    so_dieu_to_chunk: dict[str, dict[int, str]] = {}

    for chunk in chunks:
        so_dieu = _so_dieu_tham_chieu(chunk["article_number"])
        if so_dieu is None:
            continue

        doc_key = chunk["doc_id"]
        doc_map = so_dieu_to_chunk.setdefault(doc_key, {})

        if so_dieu in doc_map:
            raise ValueError(
                "Duplicate numeric article number in active chunks: "
                f"document={doc_key}, article={so_dieu}"
            )

        doc_map[so_dieu] = chunk["chunk_id"]

    ten_luat_theo_doc = {
        doc["doc_id"]: doc["title"]
        for doc in documents
    }

    print(
        f"Read {len(chunks)} active chunks and "
        f"{len(documents)} legal documents from PostgreSQL"
    )

    # All graph modifications happen in one transaction.
    with _get_driver().session() as neo:
        stats = neo.execute_write(
            _build_graph_transaction,
            documents,
            chunks,
            so_dieu_to_chunk,
            ten_luat_theo_doc,
        )

    # Verify the committed graph.
    with _get_driver().session() as neo:
        so_article = neo.run(
            "MATCH (a:Article) RETURN count(a) AS total"
        ).single()["total"]

        so_chapter = neo.run(
            "MATCH (c:Chapter) RETURN count(c) AS total"
        ).single()["total"]

        so_doc = neo.run(
            "MATCH (d:LegalDocument) RETURN count(d) AS total"
        ).single()["total"]

        so_part_of = neo.run(
            "MATCH ()-[:PART_OF]->() RETURN count(*) AS total"
        ).single()["total"]

        so_contains = neo.run(
            "MATCH ()-[:CONTAINS]->() RETURN count(*) AS total"
        ).single()["total"]

        so_references = neo.run(
            "MATCH ()-[:REFERENCES]->() RETURN count(*) AS total"
        ).single()["total"]

    print(
        f"Built {stats['documents']} LegalDocument nodes, "
        f"{stats['articles']} Article nodes"
    )
    print(
        f"Processed {stats['chapters']} chapter relationships and "
        f"{stats['references']} REFERENCES"
    )
    print(
        f"Skipped {stats['missing_references']} references "
        "whose target article is not in the active corpus"
    )
    print(
        f"Neo4j verification: {so_doc} LegalDocument, "
        f"{so_chapter} Chapter, {so_article} Article"
    )
    print(
        f"Relationships: {so_contains} CONTAINS, "
        f"{so_part_of} PART_OF, {so_references} REFERENCES"
    )
    # Return build statistics for Admin synchronization.
    stats["verification"] = {
        "documents": so_doc,
        "chapters": so_chapter,
        "articles": so_article,
        "contains": so_contains,
        "part_of": so_part_of,
        "references": so_references,
    }

    return stats

if __name__ == "__main__":
    build_graph()
