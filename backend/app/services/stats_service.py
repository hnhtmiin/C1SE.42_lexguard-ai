
"""Business logic for anonymous admin statistics."""

from app.repositories import stats_repository


def get_overview(db):
    return stats_repository.get_overview(db)


def get_risks(db):
    distribution = stats_repository.get_risk_statistics(db)

    return {
        "distribution": distribution,
        "total_clauses": sum(item["count"] for item in distribution),
    }


def get_contracts(db):
    distribution = stats_repository.get_contract_statistics(db)

    return {
        "distribution": distribution,
        "total_analyses": sum(item["count"] for item in distribution),
    }


def get_trends(db, period: str):
    return {
        "period": period,
        "data": stats_repository.get_trend_statistics(db, period),
    }


def get_violations(db):
    categories = stats_repository.get_violation_statistics(db)

    return {
        "total_violations": sum(item["count"] for item in categories),
        "categories": categories,
    }
