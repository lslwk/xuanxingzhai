"""growth checkin invite

Revision ID: c45d68800557
Revises: d4b8e91f2c67
Create Date: 2026-12-16 11:42:54.030678

只新增增长相关表（签到、推荐码、邀请）。不含其它表的字段变更。
"""

from __future__ import annotations

from alembic import op
import sqlalchemy as sa


revision = 'c45d68800557'
down_revision = 'd4b8e91f2c67'
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table('check_ins',
        sa.Column('id', sa.Uuid(), nullable=False),
        sa.Column('user_id', sa.Uuid(), nullable=False),
        sa.Column('check_date', sa.Date(), nullable=False),
        sa.Column('streak', sa.Integer(), nullable=False),
        sa.Column('reward_type', sa.String(length=32), nullable=False),
        sa.Column('reward_amount', sa.Integer(), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(['user_id'], ['users.id'], name=op.f('fk_check_ins_user_id_users'), ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_check_ins')),
        sa.UniqueConstraint('user_id', 'check_date', name='uq_checkin_day'),
    )
    with op.batch_alter_table('check_ins', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_check_ins_check_date'), ['check_date'], unique=False)
        batch_op.create_index(batch_op.f('ix_check_ins_created_at'), ['created_at'], unique=False)
        batch_op.create_index(batch_op.f('ix_check_ins_user_id'), ['user_id'], unique=False)

    op.create_table('invites',
        sa.Column('id', sa.Uuid(), nullable=False),
        sa.Column('inviter_user_id', sa.Uuid(), nullable=False),
        sa.Column('invitee_user_id', sa.Uuid(), nullable=False),
        sa.Column('code', sa.String(length=16), nullable=False),
        sa.Column('reward_inviter', sa.Integer(), nullable=False),
        sa.Column('reward_invitee', sa.Integer(), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(['invitee_user_id'], ['users.id'], name=op.f('fk_invites_invitee_user_id_users'), ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['inviter_user_id'], ['users.id'], name=op.f('fk_invites_inviter_user_id_users'), ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_invites')),
        sa.UniqueConstraint('invitee_user_id', name='uq_invite_invitee'),
    )
    with op.batch_alter_table('invites', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_invites_created_at'), ['created_at'], unique=False)
        batch_op.create_index(batch_op.f('ix_invites_invitee_user_id'), ['invitee_user_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_invites_inviter_user_id'), ['inviter_user_id'], unique=False)

    op.create_table('referral_codes',
        sa.Column('code', sa.String(length=16), nullable=False),
        sa.Column('user_id', sa.Uuid(), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(['user_id'], ['users.id'], name=op.f('fk_referral_codes_user_id_users'), ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('code', name=op.f('pk_referral_codes')),
    )
    with op.batch_alter_table('referral_codes', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_referral_codes_created_at'), ['created_at'], unique=False)
        batch_op.create_index(batch_op.f('ix_referral_codes_user_id'), ['user_id'], unique=True)


def downgrade() -> None:
    with op.batch_alter_table('referral_codes', schema=None) as batch_op:
        batch_op.drop_index(batch_op.f('ix_referral_codes_user_id'))
        batch_op.drop_index(batch_op.f('ix_referral_codes_created_at'))
    op.drop_table('referral_codes')

    with op.batch_alter_table('invites', schema=None) as batch_op:
        batch_op.drop_index(batch_op.f('ix_invites_inviter_user_id'))
        batch_op.drop_index(batch_op.f('ix_invites_invitee_user_id'))
        batch_op.drop_index(batch_op.f('ix_invites_created_at'))
    op.drop_table('invites')

    with op.batch_alter_table('check_ins', schema=None) as batch_op:
        batch_op.drop_index(batch_op.f('ix_check_ins_user_id'))
        batch_op.drop_index(batch_op.f('ix_check_ins_created_at'))
        batch_op.drop_index(batch_op.f('ix_check_ins_check_date'))
    op.drop_table('check_ins')
