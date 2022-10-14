"""add alias column to accounts

Revision ID: 628e3c85d9b0
Revises: fc8b292f9cc8
Create Date: 2022-09-30 10:26:46.229496

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '628e3c85d9b0'
down_revision = 'fc8b292f9cc8'
branch_labels = None
depends_on = None


def upgrade():
  op.add_column('account', sa.Column('alias', sa.String(256), nullable=True, unique=True))


def downgrade():
  op.drop_column('account', 'alias')
