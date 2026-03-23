"""Add purchase history table

Revision ID: 91b94dd5d5d7
Revises: 3ee6567e9ba5
Create Date: 2026-03-23 13:10:00.000000

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = "91b94dd5d5d7"
down_revision = "3ee6567e9ba5"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "purchase_history",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("order_id", sa.Integer(), nullable=True),
        sa.Column("product_name", sa.String(length=150), nullable=False),
        sa.Column("quantity", sa.Integer(), nullable=False),
        sa.Column("unit_price", sa.Float(), nullable=False),
        sa.Column("total_price", sa.Float(), nullable=False),
        sa.Column("status", sa.String(length=50), nullable=False),
        sa.Column("purchased_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["order_id"], ["order.id"]),
        sa.ForeignKeyConstraint(["user_id"], ["user.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_purchase_history_order_id"), "purchase_history", ["order_id"], unique=False)
    op.create_index(op.f("ix_purchase_history_user_id"), "purchase_history", ["user_id"], unique=False)


def downgrade():
    op.drop_index(op.f("ix_purchase_history_user_id"), table_name="purchase_history")
    op.drop_index(op.f("ix_purchase_history_order_id"), table_name="purchase_history")
    op.drop_table("purchase_history")
