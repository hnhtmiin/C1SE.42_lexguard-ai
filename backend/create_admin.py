import os

from sqlalchemy.exc import SQLAlchemyError

from app.core.database import SessionLocal
from app.core.security import hash_password
from app.models.user import User, UserRole, AuthProvider


ADMIN_EMAIL = os.getenv("ADMIN_EMAIL")
ADMIN_PASSWORD = os.getenv("ADMIN_PASSWORD")


def create_admin():
    if not ADMIN_EMAIL or not ADMIN_PASSWORD:
        raise ValueError(
            "Please set ADMIN_EMAIL and ADMIN_PASSWORD environment variables."
        )

    if len(ADMIN_PASSWORD) < 8:
        raise ValueError("Admin password must contain at least 8 characters.")

    db = SessionLocal()

    try:
        existing_user = (
            db.query(User)
            .filter(User.email == ADMIN_EMAIL)
            .first()
        )

        if existing_user:
            print(f"Account {ADMIN_EMAIL} already exists.")
            print(f"Role: {existing_user.role.value}")
            print(f"Active: {existing_user.is_active}")
            return

        admin = User(
            email=ADMIN_EMAIL,
            password_hash=hash_password(ADMIN_PASSWORD),
            auth_provider=AuthProvider.local,
            role=UserRole.admin,
            is_active=True,
        )

        db.add(admin)
        db.commit()
        db.refresh(admin)

        print("ADMIN ACCOUNT CREATED SUCCESSFULLY.")
        print(f"Email: {ADMIN_EMAIL}")
        print(f"Role: {admin.role.value}")
        print(f"Active: {admin.is_active}")
        print(f"User ID: {admin.id}")

    except SQLAlchemyError as error:
        db.rollback()
        print("Database error:")
        print(error)

    except Exception as error:
        db.rollback()
        print("Error:")
        print(error)

    finally:
        db.close()


if __name__ == "__main__":
    create_admin()