"""Add status to order

Revision ID: 6bc0d6e0332c
Revises: f8308e6f3a0a
Create Date: 2026-03-23 15:05:00.000000

"""
from alembic import op
import sqlalchemy as sa


revision = "6bc0d6e0332c"
down_revision = "f8308e6f3a0a"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column("order", sa.Column("status", sa.String(length=50), nullable=False, server_default="Awaiting Shipment"))
    op.alter_column("order", "status", server_default=None)


def downgrade():
    op.drop_column("order", "status")
