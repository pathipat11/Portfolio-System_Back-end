"""add vendors skills access experience user_skills email_outbox

Revision ID: 46b31747d814
Revises: c6865e458353
Create Date: 2026-02-05 10:33:34.968691

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = '46b31747d814'
down_revision: Union[str, Sequence[str], None] = 'c6865e458353'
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