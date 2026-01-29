"""fix updated_at defaults

Revision ID: 203bdbe02ec1
Revises: 6b2194cd67d4
Create Date: 2026-01-28 21:50:30.655522

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '203bdbe02ec1'
down_revision: Union[str, Sequence[str], None] = '6b2194cd67d4'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    pass


def downgrade() -> None:
    """Downgrade schema."""
    pass
