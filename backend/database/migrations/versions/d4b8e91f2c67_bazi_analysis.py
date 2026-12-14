"""bazi chart analysis

八字结论层（格局、喜用神、三垣）随规则版本落库，避免引擎升级后历史命盘结论漂移。

Revision ID: d4b8e91f2c67
Revises: c3f9a71d5e20
Create Date: 2026-12-08 12:00:00.000000

"""

from __future__ import annotations

from alembic import op
import sqlalchemy as sa
import backend.core.database


revision = 'd4b8e91f2c67'
down_revision = 'c3f9a71d5e20'
branch_labels = None
depends_on = None


def upgrade() -> None:
    with op.batch_alter_table('bazi_charts', schema=None) as batch_op:
        batch_op.add_column(sa.Column('analysis', backend.core.database.JSONVariant, nullable=True))


def downgrade() -> None:
    with op.batch_alter_table('bazi_charts', schema=None) as batch_op:
        batch_op.drop_column('analysis')
