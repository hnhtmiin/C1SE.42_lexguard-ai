
"""Add profile fields to users."""

from alembic import op
import sqlalchemy as sa


revision = "0004_user_profile_fields"
down_revision = "0004_analysis_updated_at"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "users",
        sa.Column("name", sa.String(length=100), nullable=True),
    )
    op.add_column(
        "users",
        sa.Column("gender", sa.String(length=20), nullable=True),
    )
    op.add_column(
        "users",
        sa.Column("birth_date", sa.Date(), nullable=True),
    )


def downgrade() -> None:
    op.drop_column("users", "birth_date")
    op.drop_column("users", "gender")
    op.drop_column("users", "name")
