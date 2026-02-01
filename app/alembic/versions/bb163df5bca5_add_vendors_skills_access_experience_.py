"""add vendors skills access experience user_skills email_outbox

Revision ID: bb163df5bca5
Revises: 46b31747d814
Create Date: 2026-02-05 10:34:53.395246

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = 'bb163df5bca5'
down_revision: Union[str, Sequence[str], None] = '46b31747d814'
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