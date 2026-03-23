"""Add is_admin flag to user

Revision ID: f8308e6f3a0a
Revises: 91b94dd5d5d7
Create Date: 2026-03-23 14:20:00.000000

"""
from alembic import op
import sqlalchemy as sa


revision = "f8308e6f3a0a"
down_revision = "91b94dd5d5d7"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column("user", sa.Column("is_admin", sa.Boolean(), nullable=False, server_default=sa.false()))
    op.alter_column("user", "is_admin", server_default=None)


def downgrade():
    op.drop_column("user", "is_admin")
