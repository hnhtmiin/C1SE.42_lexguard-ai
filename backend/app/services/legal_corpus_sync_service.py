
"""Synchronize the PostgreSQL legal corpus to FAISS and Neo4j."""

import logging
from typing import Any

logger = logging.getLogger(__name__)


def sync_legal_corpus() -> dict[str, Any]:
    """
    Synchronize active legal chunks to FAISS and Neo4j.

    PostgreSQL remains the source of truth.
    Each index is synchronized independently so a failure in one
    does not prevent attempting the other.
    """

    result: dict[str, Any] = {
        "success": False,
        "faiss": {
            "success": False,
            "status": "not_started",
            "error": None,
        },
        "neo4j": {
            "success": False,
            "status": "not_started",
            "error": None,
        },
    }

    # 1. Synchronize FAISS.
    try:
        from app.rag.vector_store import build_index

        faiss_status = build_index()

        result["faiss"].update({
            "success": True,
            "status": faiss_status,
        })

        logger.info(
            "Legal corpus FAISS synchronization completed: %s",
            faiss_status,
        )

    except Exception as exc:
        logger.exception("Legal corpus FAISS synchronization failed.")

        result["faiss"].update({
            "status": "failed",
            "error": str(exc),
        })

    # 2. Synchronize Neo4j independently.
    try:
        from app.rag.graph_builder import build_graph

        graph_stats = build_graph()

        result["neo4j"].update({
            "success": True,
            "status": "built",
            "stats": graph_stats,
        })

        logger.info(
            "Legal corpus Neo4j synchronization completed: %s",
            graph_stats,
        )

    except Exception as exc:
        logger.exception("Legal corpus Neo4j synchronization failed.")

        result["neo4j"].update({
            "status": "failed",
            "error": str(exc),
        })

    result["success"] = (
        result["faiss"]["success"]
        and result["neo4j"]["success"]
    )

    result["status"] = (
        "synced"
        if result["success"]
        else "partial_failure"
    )

    return result
