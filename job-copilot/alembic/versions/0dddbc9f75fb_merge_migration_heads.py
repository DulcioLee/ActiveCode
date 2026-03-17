"""merge migration heads

Revision ID: 0dddbc9f75fb
Revises: 0f86a0a7c425, add_phase1_fields
Create Date: 2026-03-16 16:06:56.706297

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '0dddbc9f75fb'
down_revision: Union[str, Sequence[str], None] = ('0f86a0a7c425', 'add_phase1_fields')
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    pass


def downgrade() -> None:
    """Downgrade schema."""
    pass
