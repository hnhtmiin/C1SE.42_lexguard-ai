
"""add legal appendices

Revision ID: 8ebc6ea00ad1
Revises: d15931082bea
Create Date: 2026-12-07 21:05:17.801026
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = "8ebc6ea00ad1"
down_revision: Union[str, None] = "d15931082bea"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "legal_appendices",
        sa.Column(
            "id",
            sa.UUID(),
            server_default=sa.text("gen_random_uuid()"),
            nullable=False,
        ),
        sa.Column("legal_document_id", sa.UUID(), nullable=False),
        sa.Column("appendix_number", sa.String(length=50), nullable=False),
        sa.Column("title", sa.String(length=255), nullable=True),
        sa.Column("content", sa.Text(), nullable=False),
        sa.Column(
            "is_active",
            sa.Boolean(),
            server_default=sa.text("true"),
            nullable=False,
        ),
        sa.Column("law_title_snapshot", sa.String(length=255), nullable=True),
        sa.ForeignKeyConstraint(
            ["legal_document_id"],
            ["legal_documents.id"],
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id"),
    )

    op.create_index(
        "idx_legal_appendices_document_number",
        "legal_appendices",
        ["legal_document_id", "appendix_number"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index(
        "idx_legal_appendices_document_number",
        table_name="legal_appendices",
    )
    op.drop_table("legal_appendices")
