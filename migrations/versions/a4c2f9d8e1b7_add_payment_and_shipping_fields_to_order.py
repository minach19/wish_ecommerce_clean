"""Add payment and shipping fields to order

Revision ID: a4c2f9d8e1b7
Revises: 6bc0d6e0332c
Create Date: 2026-03-24 11:30:00.000000

"""
from alembic import op
import sqlalchemy as sa


revision = "a4c2f9d8e1b7"
down_revision = "6bc0d6e0332c"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column("order", sa.Column("payment_method", sa.String(length=50), nullable=False, server_default="card"))
    op.add_column("order", sa.Column("payment_status", sa.String(length=50), nullable=False, server_default="Pending"))
    op.add_column("order", sa.Column("shipping_method", sa.String(length=50), nullable=False, server_default="standard"))
    op.add_column("order", sa.Column("shipping_name", sa.String(length=120), nullable=False, server_default=""))
    op.add_column("order", sa.Column("shipping_phone", sa.String(length=30), nullable=False, server_default=""))
    op.add_column("order", sa.Column("shipping_address_line1", sa.String(length=180), nullable=False, server_default=""))
    op.add_column("order", sa.Column("shipping_address_line2", sa.String(length=180), nullable=True))
    op.add_column("order", sa.Column("shipping_city", sa.String(length=120), nullable=False, server_default=""))
    op.add_column("order", sa.Column("shipping_postal_code", sa.String(length=30), nullable=False, server_default=""))
    op.add_column("order", sa.Column("shipping_country", sa.String(length=120), nullable=False, server_default=""))
    op.add_column("order", sa.Column("delivery_notes", sa.Text(), nullable=True))

    op.alter_column("order", "payment_method", server_default=None)
    op.alter_column("order", "payment_status", server_default=None)
    op.alter_column("order", "shipping_method", server_default=None)
    op.alter_column("order", "shipping_name", server_default=None)
    op.alter_column("order", "shipping_phone", server_default=None)
    op.alter_column("order", "shipping_address_line1", server_default=None)
    op.alter_column("order", "shipping_city", server_default=None)
    op.alter_column("order", "shipping_postal_code", server_default=None)
    op.alter_column("order", "shipping_country", server_default=None)


def downgrade():
    op.drop_column("order", "delivery_notes")
    op.drop_column("order", "shipping_country")
    op.drop_column("order", "shipping_postal_code")
    op.drop_column("order", "shipping_city")
    op.drop_column("order", "shipping_address_line2")
    op.drop_column("order", "shipping_address_line1")
    op.drop_column("order", "shipping_phone")
    op.drop_column("order", "shipping_name")
    op.drop_column("order", "shipping_method")
    op.drop_column("order", "payment_status")
    op.drop_column("order", "payment_method")
