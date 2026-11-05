"""Business logic for Admin analysis management."""

from math import ceil

from app.repositories.analysis_repository import AnalysisRepository


def get_analyses(
    db,
    *,
    page: int = 1,
    page_size: int = 10,
    search: str | None = None,
    status: str | None = None,
    contract_type: str | None = None,
):
    repository = AnalysisRepository(db)

    rows, total = repository.list_admin_analyses(
        page=page,
        page_size=page_size,
        search=search,
        status=status,
        contract_type=contract_type,
    )

    items = []

    for session, total_clauses, high, medium, low in rows:
        items.append({
            "session_id": session.id,
            "contract_type": (
                session.contract_type.value
                if hasattr(session.contract_type, "value")
                else str(session.contract_type)
            ),
            "source_type": (
                session.source_type.value
                if hasattr(session.source_type, "value")
                else str(session.source_type)
            ),
            "status": (
                session.status.value
                if hasattr(session.status, "value")
                else str(session.status)
            ),
            "created_at": session.created_at,
            "completed_at": session.completed_at,
            "total_clauses": total_clauses,
            "high_risk": high,
            "medium_risk": medium,
            "low_risk": low,
        })

    return {
        "items": items,
        "page": page,
        "page_size": page_size,
        "total": total,
        "total_pages": ceil(total / page_size) if total else 0,
    }