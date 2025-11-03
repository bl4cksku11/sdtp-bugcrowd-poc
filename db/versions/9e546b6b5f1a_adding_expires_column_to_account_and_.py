"""Adding expires column to account and subfiles tables

Revision ID: 9e546b6b5f1a
Revises: 7985bab73211
Create Date: 2025-10-17 02:03:38.052224

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '9e546b6b5f1a'
down_revision = '7985bab73211'
branch_labels = None
depends_on = None


def upgrade():
  # add expiration column to account table
  op.add_column('account', sa.Column('expiration', sa.Integer(), nullable=True))

  # add expires column to subfiles table and fill with values from file table
  op.add_column('subfiles', sa.Column('expires', sa.DateTime(), nullable=True, index=True))

  # Update the subfiles table to store the expires field from the file table
  op.execute('UPDATE subfiles SET subfiles.expires = f.expires FROM file AS f WHERE f.fid = subfiles.fid')

  op.alter_column('file', 'expires', existing_type=sa.DateTime(), nullable=True)

def downgrade():
  # Update the file table to store the max expires field from the subfiles table
  op.execute('UPDATE file AS f SET expires = s.max_expires FROM' \
             '(SELECT fid, MAX(expires) as max_expires FROM subfiles GROUP BY fid) AS s ' \
             'WHERE f.fid = s.fid')
  op.alter_column('file', 'expires', existing_type=sa.DateTime(), nullable=False, index=True)
  op.drop_column('account', 'expiration')
  op.drop_column('subfiles', 'expiration')