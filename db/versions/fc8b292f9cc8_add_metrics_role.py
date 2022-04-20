"""Add metrics role

Revision ID: fc8b292f9cc8
Revises: 5dac4e0dcd88
Create Date: 2022-04-19 14:25:42.523810

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = 'fc8b292f9cc8'
down_revision = '5dac4e0dcd88'
branch_labels = None
depends_on = None


def upgrade():
  op.drop_constraint('account_role_check', 'account', 'check')
  op.create_check_constraint('account_role_check', 'account', "role in ('admin', 'provider', 'subscriber', 'metrics')")
  pass


def downgrade():
  op.drop_constraint('account_role_check', 'account', 'check')
  op.create_check_constraint('account_role_check', 'account', "role in ('admin', 'provider', 'subscriber')")
  pass
