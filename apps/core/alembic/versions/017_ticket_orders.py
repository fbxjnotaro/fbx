"""Ticket orders for events sold on fbx

Revision ID: 017
Revises: 016
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "017"
down_revision: Union[str, None] = "016"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "orders",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("event_id", sa.Uuid(), nullable=False),
        sa.Column("buyer_id", sa.String(length=128), nullable=False),
        sa.Column("business_id", sa.Uuid(), nullable=False),
        sa.Column("status", sa.String(length=16), nullable=False),
        sa.Column("amount_cents", sa.Integer(), nullable=False),
        sa.Column("commission_cents", sa.Integer(), nullable=False),
        sa.Column("currency", sa.String(length=3), nullable=False),
        sa.Column("vat_cents", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("locale", sa.String(length=8), nullable=False, server_default="en"),
        sa.Column("seller_name", sa.String(length=255), nullable=False),
        sa.Column("seller_legal_name", sa.String(length=255), nullable=True),
        sa.Column("seller_street", sa.String(length=255), nullable=True),
        sa.Column("seller_postal_code", sa.String(length=4), nullable=True),
        sa.Column("seller_city", sa.String(length=100), nullable=True),
        sa.Column("seller_uid", sa.String(length=15), nullable=True),
        sa.Column("seller_vat_rate_bps", sa.Integer(), nullable=True),
        sa.Column("stripe_invoice_id", sa.String(length=255), nullable=True),
        sa.Column("stripe_payment_intent_id", sa.String(length=255), nullable=True),
        sa.Column("invoice_number", sa.String(length=64), nullable=True),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("paid_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("confirmation_sent_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(["event_id"], ["events.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["buyer_id"], ["users.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["business_id"], ["connect_sellers.business_id"], ondelete="RESTRICT"),
        sa.UniqueConstraint("stripe_invoice_id"),
        sa.UniqueConstraint("stripe_payment_intent_id"),
        sa.CheckConstraint(
            "amount_cents > 0 AND commission_cents BETWEEN 0 AND amount_cents",
            name="ck_orders_amounts",
        ),
        sa.CheckConstraint(
            "status <> 'paid' OR (paid_at IS NOT NULL AND stripe_payment_intent_id IS NOT NULL"
            " AND stripe_invoice_id IS NOT NULL)",
            name="ck_orders_paid",
        ),
    )
    op.create_index("ix_orders_buyer_id", "orders", ["buyer_id"])
    op.create_index("ix_orders_business_id", "orders", ["business_id"])
    op.create_index(
        "uq_orders_active",
        "orders",
        ["event_id", "buyer_id"],
        unique=True,
        postgresql_where=sa.text("status IN ('pending','paid')"),
    )


def downgrade() -> None:
    op.drop_index("uq_orders_active", table_name="orders")
    op.drop_index("ix_orders_business_id", table_name="orders")
    op.drop_index("ix_orders_buyer_id", table_name="orders")
    op.drop_table("orders")
