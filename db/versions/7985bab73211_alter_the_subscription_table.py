"""alter the subscription table

Revision ID: 7985bab73211
Revises: fa078a7c5aea
Create Date: 2025-06-30 20:30:18.806470

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '7985bab73211'
down_revision = 'fa078a7c5aea'
branch_labels = None
depends_on = None


def upgrade():
  op.rename_table('subscription', 'old_subscription')
  op.create_table('subscription',
    sa.Column('sid', sa.Text(),       nullable=False),
    sa.Column('uid', sa.BigInteger(), sa.ForeignKey('account.uid', ondelete='CASCADE')),
    sa.Column('tags', sa.ARRAY(sa.String(128)),  nullable=False),
    sa.PrimaryKeyConstraint('sid')
  )
  op.create_index('idx_subscription_tags', 'subscription', ['tags'], postgresql_using='gin')
  op.execute('''
             INSERT INTO subscription 
             SELECT sid, uid, ARRAY_AGG(tag ORDER BY tag) as tags 
             FROM old_subscription 
             GROUP BY sid, uid
             ''')
  op.drop_table('old_subscription')


def downgrade():
  op.rename_table('subscription', 'new_subscription')
  op.create_table('subscription',
    sa.Column('sid', sa.Text(),       nullable=False),
    sa.Column('uid', sa.BigInteger(), sa.ForeignKey('account.uid', ondelete='CASCADE')),
    sa.Column('tag', sa.String(128),  nullable=False),
    sa.PrimaryKeyConstraint('sid', 'tag')
  )
  op.execute('''
             INSERT INTO subscription
             SELECT sid, uid, tag
             FROM new_subscription, UNNEST(tags) AS tag
             ORDER BY subscription, uid, tag
             ''')
  op.drop_table('new_subscription')
