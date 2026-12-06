
"""Add historical version support to legal chunks."""

from alembic import op
import sqlalchemy as sa


revision = "0006_legal_chunk_history"
down_revision = "0005_repair_analysis_updated_at"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "legal_chunks",
        sa.Column(
            "is_active",
            sa.Boolean(),
            nullable=False,
            server_default=sa.true(),
        ),
    )

    op.add_column(
        "legal_chunks",
        sa.Column(
            "law_title_snapshot",
            sa.String(length=255),
            nullable=True,
        ),
    )

    # Preserve the legal document title for existing historical chunks.
    op.execute(
        """
        UPDATE legal_chunks AS chunk
        SET law_title_snapshot = document.title
        FROM legal_documents AS document
        WHERE chunk.legal_document_id = document.id
          AND chunk.law_title_snapshot IS NULL
        """
    )

    op.create_index(
        "ix_legal_chunks_is_active",
        "legal_chunks",
        ["is_active"],
    )


def downgrade() -> None:
    op.drop_index(
        "ix_legal_chunks_is_active",
        table_name="legal_chunks",
    )

    op.drop_column("legal_chunks", "law_title_snapshot")
    op.drop_column("legal_chunks", "is_active")
