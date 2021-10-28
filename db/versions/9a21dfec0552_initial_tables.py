"""Initial Tables

Revision ID: 9a21dfec0552
Revises:
Create Date: 2021-09-17 17:16:36.361318

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '9a21dfec0552'
down_revision = None
branch_labels = None
depends_on = None


def upgrade():
  op.create_table('file',
    sa.Column('fid',      sa.BigInteger(), primary_key=True),
    sa.Column('name',     sa.String(256),  nullable=False, index=True),
    sa.Column('location', sa.String(2048), nullable=False),
    sa.Column('checksum', sa.String(256),  nullable=False),
    sa.Column('size',     sa.BigInteger(), nullable=False),
    sa.Column('expires',  sa.DateTime(),   nullable=False, index=True),
    sa.Column('extra',    sa.Text()),
  )
  op.create_table('filetags',
    sa.Column('fid', sa.BigInteger(), sa.ForeignKey('file.fid', ondelete='CASCADE'), nullable=False),
    sa.Column('tag', sa.String(128),  nullable=False),
    sa.PrimaryKeyConstraint('fid','tag'),
  )
  op.create_table('account',
    sa.Column('uid',      sa.BigInteger(), primary_key=True),
    sa.Column('username', sa.String(256),  nullable=True, unique=True, index=True),
    sa.Column('role',     sa.String(64),   sa.CheckConstraint("role in ('admin', 'provider', 'subscriber')")),
  )
  op.create_table('subscription',
    sa.Column('sid', sa.Text(),       nullable=False),
    sa.Column('uid', sa.BigInteger(), sa.ForeignKey('account.uid', ondelete='CASCADE')),
    sa.Column('tag', sa.String(128),  nullable=False),
    sa.PrimaryKeyConstraint('sid', 'tag')
  )
  op.create_table('subfiles',
    sa.Column('uid', sa.BigInteger(), sa.ForeignKey('account.uid', ondelete='CASCADE'), nullable=False),
    sa.Column('fid', sa.BigInteger(), sa.ForeignKey('file.fid',    ondelete='CASCADE'), nullable=False),
    sa.PrimaryKeyConstraint('uid', 'fid'),
  )
  op.create_table('pending_accounts',
    sa.Column('uid',         sa.BigInteger(), primary_key=True),
    sa.Column('username',    sa.String(256),  nullable=False, unique=True),
    sa.Column('create_time', sa.DateTime(),   nullable=False, index=True),
    sa.Column('expire_time', sa.DateTime(),   nullable=False)
  )

def downgrade():
  op.drop_table('pending_accounts')
  op.drop_table('subfiles')
  op.drop_table('subscription')
  op.drop_table('account')
  op.drop_table('filetags')
  op.drop_table('file')
  pass
