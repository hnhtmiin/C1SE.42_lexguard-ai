
"""Add attempt_count to password_reset_tokens."""

from alembic import op
import sqlalchemy as sa


revision = "0003_reset_otp_attempts"
down_revision = "0002_password_reset_tokens"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "password_reset_tokens",
        sa.Column(
            "attempt_count",
            sa.Integer(),
            nullable=False,
            server_default=sa.text("0"),
        ),
    )


def downgrade() -> None:
    op.drop_column(
        "password_reset_tokens",
        "attempt_count",
    )
