"""merge legal corpus migration heads

Revision ID: d15931082bea
Revises: 0005_backfill_generated_history, 0006_legal_chunk_history
Create Date: 2026-12-07 21:01:41.164129

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'd15931082bea'
down_revision: Union[str, None] = ('0005_backfill_generated_history', '0006_legal_chunk_history')
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    pass


def downgrade() -> None:
    pass
