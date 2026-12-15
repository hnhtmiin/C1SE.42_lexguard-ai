"""Phase 1: metadata columns for legal_documents/legal_chunks + law_type 'housing'.

Revision ID: 0007_corpus_metadata
Revises: 8ebc6ea00ad1
"""
from alembic import op
import sqlalchemy as sa

revision = "0007_corpus_metadata"
down_revision = "8ebc6ea00ad1"
branch_labels = None
depends_on = None

_DOC_COLS = [
    ("document_code", sa.String(50)),
    ("document_type", sa.String(20)),
    ("issuing_body", sa.String(255)),
    ("effective_from", sa.Date()),
    ("effective_to", sa.Date()),
    ("status", sa.String(20)),
    ("amended_by", sa.String(50)),
    ("replaced_by", sa.String(50)),
    ("source_url", sa.String(500)),
]


def upgrade() -> None:
    # PG: ADD VALUE không chạy trong transaction của migration → COMMIT/BEGIN quanh nó.
    op.execute(sa.text("COMMIT"))
    op.execute(sa.text("ALTER TYPE law_type ADD VALUE IF NOT EXISTS 'housing'"))
    op.execute(sa.text("BEGIN"))
    for name, typ in _DOC_COLS:
        op.add_column("legal_documents", sa.Column(name, typ, nullable=True))
    op.add_column("legal_chunks", sa.Column("article_no", sa.Integer(), nullable=True))
    op.add_column(
        "legal_chunks",
        sa.Column("is_substantive", sa.Boolean(), nullable=False, server_default="true"),
    )
    op.add_column("legal_chunks", sa.Column("parent_article", sa.String(50), nullable=True))

    # Backfill derivable metadata only — never invent legal facts.
    op.execute("UPDATE legal_documents SET document_code = version WHERE document_code IS NULL")
    op.execute(
        "UPDATE legal_documents SET effective_from = effective_date WHERE effective_from IS NULL"
    )
    op.execute("UPDATE legal_documents SET status = 'in_force' WHERE status IS NULL")
    op.execute(
        """
        UPDATE legal_documents SET document_type = CASE
            WHEN version LIKE '%/NĐ-CP' THEN 'decree'
            WHEN version LIKE '%TT-%' THEN 'circular'
            WHEN version LIKE '%/QH%' THEN 'law'
            ELSE NULL END
        WHERE document_type IS NULL
        """
    )
    op.execute(
        r"""
        UPDATE legal_chunks SET article_no = substring(article_number from '(\d+)')::int
        WHERE article_no IS NULL AND article_number ~ '^Điều \d+'
        """
    )


def downgrade() -> None:
    op.drop_column("legal_chunks", "parent_article")
    op.drop_column("legal_chunks", "is_substantive")
    op.drop_column("legal_chunks", "article_no")
    for name, _ in reversed(_DOC_COLS):
        op.drop_column("legal_documents", name)
    # PG cannot drop an enum value; 'housing' stays (unused after downgrade).
