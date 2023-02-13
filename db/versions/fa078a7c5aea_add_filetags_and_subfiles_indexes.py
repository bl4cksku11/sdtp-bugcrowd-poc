"""Add filetags and subfiles indexes

Revision ID: fa078a7c5aea
Revises: 628e3c85d9b0
Create Date: 2023-02-13 09:36:45.738485

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = 'fa078a7c5aea'
down_revision = '628e3c85d9b0'
branch_labels = None
depends_on = None


def upgrade():
  op.create_index('idx_filetags_tag', 'filetags', ['tag'])
  op.create_index('idx_subfiles_uid', 'subfiles', ['uid'])
  pass


def downgrade():
  op.drop_index('idx_subfiles_uid')
  op.drop_index('idx_filestags_tag')
  pass
