
"""Business logic for Admin account management."""

from math import ceil

from app.models.user import UserRole
from app.repositories.user_repository import UserRepository
from fastapi import HTTPException, status
from uuid import UUID

from app.models.user import UserRole
from app.models.user import UserRole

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
def update_account_status(
    db,
    *,
    account_id: UUID,
    is_active: bool,
    current_admin_id: UUID,
):
    repository = UserRepository(db)

    user = repository.get_by_id(account_id)

    if user is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={
                "code": "ACCOUNT_NOT_FOUND",
                "message": "Account not found.",
            },
        )
    if user.role.value == "admin" and not is_active:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={
                "code": "CANNOT_DEACTIVATE_ADMIN",
                "message": "Administrator accounts cannot be deactivated.",
            },
        )
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={
                "code": "CANNOT_DEACTIVATE_ADMIN",
                "message": "Administrator accounts cannot be deactivated.",
            },
        )
    if user.id == current_admin_id and not is_active:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={
                "code": "CANNOT_DEACTIVATE_SELF",
                "message": "You cannot deactivate your own administrator account.",
            },
        )

    try:
        repository.update_account_status(user, is_active)
        db.commit()
        db.refresh(user)

        return {
            "id": user.id,
            "is_active": user.is_active,
        }

    except Exception:
        db.rollback()
        raise