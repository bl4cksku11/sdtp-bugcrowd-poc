"""Callback

Revision ID: 5dac4e0dcd88
Revises: 9a21dfec0552
Create Date: 2021-11-17 17:00:00

"""
from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision = '5dac4e0dcd88'
down_revision = '9a21dfec0552'
branch_labels = None
depends_on = None

def upgrade():
  op.create_index('idx_subfiles_fid', 'subfiles', ['fid'])
  op.add_column('file',
    sa.Column('callback', sa.String(256), nullable=True)
  )

def downgrade():
  op.drop_column('file', 'callback')
  op.drop_index('idx_subfiles_fid')
