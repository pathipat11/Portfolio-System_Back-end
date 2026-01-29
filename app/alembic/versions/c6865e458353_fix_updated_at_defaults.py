"""fix updated_at defaults

Revision ID: c6865e458353
Revises: 203bdbe02ec1
Create Date: 2026-01-28 21:54:41.140513

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'c6865e458353'
down_revision: Union[str, Sequence[str], None] = '203bdbe02ec1'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade():
    op.execute("ALTER TABLE users ALTER COLUMN updated_at SET DEFAULT now()")
    op.execute("ALTER TABLE teams ALTER COLUMN updated_at SET DEFAULT now()")
    op.execute("ALTER TABLE departments ALTER COLUMN updated_at SET DEFAULT now()")

def downgrade():
    op.execute("ALTER TABLE users ALTER COLUMN updated_at DROP DEFAULT")
    op.execute("ALTER TABLE teams ALTER COLUMN updated_at DROP DEFAULT")
    op.execute("ALTER TABLE departments ALTER COLUMN updated_at DROP DEFAULT")