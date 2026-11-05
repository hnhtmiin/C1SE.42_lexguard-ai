
"""Database queries for anonymous admin statistics."""

from sqlalchemy import func

from app.models.stats import AnalysisStats


def get_overview(db):
    """Get total analyses, clauses, violations, and risk counts."""

    result = db.query(
        func.count(func.distinct(AnalysisStats.anonymous_analysis_id)),
        func.count(AnalysisStats.id),
        func.count(AnalysisStats.id).filter(
            AnalysisStats.violation_category.isnot(None)
        ),
    ).one()

    risk_rows = (
        db.query(
            AnalysisStats.risk_level,
            func.count(AnalysisStats.id),
        )
        .group_by(AnalysisStats.risk_level)
        .all()
    )

    return {
        "total_analyses": result[0] or 0,
        "total_clauses": result[1] or 0,
        "total_violations": result[2] or 0,
        "risk_distribution": [
            {
                "risk_level": (
                    level.value if hasattr(level, "value") else level
                ) or "unknown",
                "count": count,
            }
            for level, count in risk_rows
        ],
    }


def get_risk_statistics(db):
    """Count clauses grouped by risk level."""

    rows = (
        db.query(
            AnalysisStats.risk_level,
            func.count(AnalysisStats.id).label("count"),
        )
        .group_by(AnalysisStats.risk_level)
        .order_by(AnalysisStats.risk_level)
        .all()
    )

    return [
        {
            "risk_level": (
                level.value if hasattr(level, "value") else level
            ) or "unknown",
            "count": count,
        }
        for level, count in rows
    ]


def get_contract_statistics(db):
    """Count distinct analyses grouped by contract type."""

    rows = (
        db.query(
            AnalysisStats.contract_type,
            func.count(
                func.distinct(AnalysisStats.anonymous_analysis_id)
            ).label("count"),
        )
        .group_by(AnalysisStats.contract_type)
        .order_by(AnalysisStats.contract_type)
        .all()
    )

    return [
        {
            "contract_type": (
                contract_type.value
                if hasattr(contract_type, "value")
                else contract_type
            ) or "unknown",
            "count": count,
        }
        for contract_type, count in rows
    ]


def get_trend_statistics(db, period: str):
    """Count distinct analyses grouped by date period."""

    date_bucket = func.date_trunc(
        period,
        AnalysisStats.created_at,
    ).label("date")

    rows = (
        db.query(
            date_bucket,
            func.count(
                func.distinct(AnalysisStats.anonymous_analysis_id)
            ).label("count"),
        )
        .group_by(date_bucket)
        .order_by(date_bucket)
        .all()
    )

    return [
        {
            "date": date.isoformat() if date else None,
            "count": count,
        }
        for date, count in rows
    ]


def get_violation_statistics(db):
    """Count clauses grouped by recorded violation category."""

    rows = (
        db.query(
            AnalysisStats.violation_category,
            func.count(AnalysisStats.id).label("count"),
        )
        .filter(AnalysisStats.violation_category.isnot(None))
        .group_by(AnalysisStats.violation_category)
        .order_by(func.count(AnalysisStats.id).desc())
        .all()
    )

    return [
        {
            "category": category,
            "count": count,
        }
        for category, count in rows
    ]
