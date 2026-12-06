"""Recover history metadata for generated drafts still in the database."""

from alembic import op


revision = "0005_backfill_generated_history"
down_revision = "0004_user_profile_fields"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("""
        INSERT INTO analysis_history (id, user_id, contract_type, created_at)
        SELECT id, user_id, contract_type, created_at
        FROM analysis_sessions
        WHERE source_type = 'generated' AND status = 'extracted'
        ON CONFLICT (id) DO NOTHING
    """)


def downgrade() -> None:
    # The recovered entries are user data and may have since been renamed.
    pass
