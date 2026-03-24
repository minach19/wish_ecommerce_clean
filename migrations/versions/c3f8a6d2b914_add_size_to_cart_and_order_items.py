"""Add size to cart and order items

Revision ID: c3f8a6d2b914
Revises: b7d31e2c4f91
Create Date: 2026-03-24 13:10:00.000000

"""
from alembic import op
import sqlalchemy as sa


revision = "c3f8a6d2b914"
down_revision = "b7d31e2c4f91"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column("cart_item", sa.Column("size", sa.String(length=10), nullable=False, server_default="M"))
    op.add_column("order_item", sa.Column("size", sa.String(length=10), nullable=False, server_default="M"))
    op.alter_column("cart_item", "size", server_default=None)
    op.alter_column("order_item", "size", server_default=None)


def downgrade():
    op.drop_column("order_item", "size")
    op.drop_column("cart_item", "size")
