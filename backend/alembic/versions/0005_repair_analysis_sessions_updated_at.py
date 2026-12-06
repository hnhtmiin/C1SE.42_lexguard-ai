
"""Repair missing updated_at column in analysis_sessions."""

from alembic import op
import sqlalchemy as sa
from sqlalchemy import inspect


revision = "0005_repair_analysis_updated_at"
down_revision = "0004_user_profile_fields"
branch_labels = None
depends_on = None


def upgrade() -> None:
    bind = op.get_bind()
    inspector = inspect(bind)

    columns = {
        column["name"]
        for column in inspector.get_columns(
            "analysis_sessions",
            schema="public",
        )
    }

    if "updated_at" not in columns:
        op.add_column(
            "analysis_sessions",
            sa.Column(
                "updated_at",
                sa.DateTime(),
                nullable=False,
                server_default=sa.text("now()"),
            ),
            schema="public",
        )


def downgrade() -> None:
    bind = op.get_bind()
    inspector = inspect(bind)

    columns = {
        column["name"]
        for column in inspector.get_columns(
            "analysis_sessions",
            schema="public",
        )
    }

    if "updated_at" in columns:
        op.drop_column(
            "analysis_sessions",
            "updated_at",
            schema="public",
        )
