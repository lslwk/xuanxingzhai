"""bazi chart lunar info

Revision ID: a1c7f4d2b8e3
Revises: 6deb0a958a29
Create Date: 2026-12-08 10:12:03.118422

"""

from __future__ import annotations

from alembic import op
import sqlalchemy as sa
import backend.core.database


revision = 'a1c7f4d2b8e3'
down_revision = '6deb0a958a29'
branch_labels = None
depends_on = None


def upgrade() -> None:
    with op.batch_alter_table('bazi_charts', schema=None) as batch_op:
        batch_op.add_column(sa.Column('lunar_info', backend.core.database.JSONVariant, nullable=True))


def downgrade() -> None:
    with op.batch_alter_table('bazi_charts', schema=None) as batch_op:
        batch_op.drop_column('lunar_info')
