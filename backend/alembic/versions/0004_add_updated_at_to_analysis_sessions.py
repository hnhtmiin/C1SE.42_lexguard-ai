
"""Add updated_at to analysis_sessions (API Contract 3.3)."""

from alembic import op
import sqlalchemy as sa


revision = "0004_analysis_updated_at"
down_revision = "0003_reset_otp_attempts"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "analysis_sessions",
        sa.Column(
            "updated_at",
            sa.DateTime(),
            nullable=False,
            server_default=sa.text("now()"),
        ),
    )


def downgrade() -> None:
    op.drop_column(
        "analysis_sessions",
        "updated_at",
    )
