"""drop guest_usage

游客免费额度机制已移除：基础排盘与塔罗对所有人免费不限次。

Revision ID: c3f9a71d5e20
Revises: a1c7f4d2b8e3
Create Date: 2026-12-08 11:20:00.000000
"""

from __future__ import annotations

from alembic import op

revision = 'c3f9a71d5e20'
down_revision = 'a1c7f4d2b8e3'
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.drop_table('guest_usage')


def downgrade() -> None:
    import sqlalchemy as sa

    op.create_table(
        'guest_usage',
        sa.Column('id', sa.Uuid(), nullable=False),
        sa.Column('user_id', sa.Uuid(), nullable=False),
        sa.Column('feature', sa.String(length=64), nullable=False),
        sa.Column('usage_date', sa.Date(), nullable=False),
        sa.Column('count', sa.Integer(), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(['user_id'], ['users.id'], name=op.f('fk_guest_usage_user_id_users'), ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_guest_usage')),
        sa.UniqueConstraint('user_id', 'feature', 'usage_date', name='uq_guest_usage_daily'),
    )
    with op.batch_alter_table('guest_usage', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_guest_usage_created_at'), ['created_at'], unique=False)
        batch_op.create_index(batch_op.f('ix_guest_usage_usage_date'), ['usage_date'], unique=False)
        batch_op.create_index(batch_op.f('ix_guest_usage_user_id'), ['user_id'], unique=False)
