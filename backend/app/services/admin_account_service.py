
"""Business logic for Admin account management."""

from math import ceil

from app.models.user import UserRole
from app.repositories.user_repository import UserRepository


def get_accounts(
    db,
    *,
    page: int = 1,
    page_size: int = 10,
    search: str | None = None,
    role: UserRole | None = None,
    is_active: bool | None = None,
):
    repository = UserRepository(db)

    users, total = repository.list_admin_accounts(
        page=page,
        page_size=page_size,
        search=search,
        role=role,
        is_active=is_active,
    )

    items = []

    for user in users:
        items.append({
            "id": user.id,
            "email": user.email,
            "role": user.role.value,
            "auth_provider": user.auth_provider.value,
            "is_active": user.is_active,
            "created_at": user.created_at,
        })

    return {
        "items": items,
        "page": page,
        "page_size": page_size,
        "total": total,
        "total_pages": ceil(total / page_size) if total else 0,
    }
