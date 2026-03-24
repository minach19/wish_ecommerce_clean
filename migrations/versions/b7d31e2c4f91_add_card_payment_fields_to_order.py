"""Add card payment fields to order

Revision ID: b7d31e2c4f91
Revises: a4c2f9d8e1b7
Create Date: 2026-03-24 12:10:00.000000

"""
from alembic import op
import sqlalchemy as sa


revision = "b7d31e2c4f91"
down_revision = "a4c2f9d8e1b7"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column("order", sa.Column("payment_reference", sa.String(length=80), nullable=True))
    op.add_column("order", sa.Column("card_holder_name", sa.String(length=120), nullable=True))
    op.add_column("order", sa.Column("card_brand", sa.String(length=30), nullable=True))
    op.add_column("order", sa.Column("card_last4", sa.String(length=4), nullable=True))


def downgrade():
    op.drop_column("order", "card_last4")
    op.drop_column("order", "card_brand")
    op.drop_column("order", "card_holder_name")
    op.drop_column("order", "payment_reference")
