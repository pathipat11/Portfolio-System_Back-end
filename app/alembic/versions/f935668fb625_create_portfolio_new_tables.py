"""create portfolio new tables

Revision ID: f935668fb625
Revises: e7eec06a2950
Create Date: 2026-02-05 10:56:57.086628

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = 'f935668fb625'
down_revision: Union[str, Sequence[str], None] = 'e7eec06a2950'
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