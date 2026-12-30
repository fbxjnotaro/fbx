"""Four ways to sell tickets, reservations, and payouts after the event

Revision ID: 021
Revises: 020
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "021"
down_revision: Union[str, None] = "020"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column("events", sa.Column("ticket_mode", sa.String(length=32), nullable=True))
    op.add_column("events", sa.Column("ticket_url", sa.String(length=2048), nullable=True))
    op.add_column("events", sa.Column("ticket_commission_bps", sa.Integer(), nullable=True))
    op.add_column(
        "events",
        sa.Column("ticket_fee_on_top", sa.Boolean(), nullable=False, server_default=sa.false()),
    )
    # Until now an event sold tickets when it had a seller, at 10 percent out of the price.
    op.execute(
        "UPDATE events SET ticket_mode = 'fbx', ticket_commission_bps = 1000"
        " WHERE business_id IN (SELECT business_id FROM connect_sellers)"
    )
    op.create_table(
        "ticket_payouts",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column(
            "business_id",
            sa.Uuid(),
            sa.ForeignKey("connect_sellers.business_id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column("amount_cents", sa.Integer(), nullable=False),
        sa.Column("stripe_payout_id", sa.String(length=255), nullable=True, unique=True),
        sa.Column("status", sa.String(length=16), nullable=False),
        sa.Column("attempts", sa.Integer(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.add_column("orders", sa.Column("event_ends_at", sa.DateTime(timezone=True), nullable=True))
    op.execute(
        "UPDATE orders SET event_ends_at = (SELECT ends_at FROM events WHERE events.id = orders.event_id)"
    )
    op.alter_column("orders", "event_ends_at", nullable=False)
    op.add_column("orders", sa.Column("payout_id", sa.Uuid(), nullable=True))
    op.create_foreign_key(
        "fk_orders_payout_id", "orders", "ticket_payouts", ["payout_id"], ["id"], ondelete="RESTRICT"
    )
    op.create_index("ix_orders_payout_id", "orders", ["payout_id"])
    op.create_table(
        "reservations",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("event_id", sa.Uuid(), sa.ForeignKey("events.id", ondelete="CASCADE"), nullable=False),
        sa.Column(
            "user_id", sa.String(length=128), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False
        ),
        sa.Column("mode", sa.String(length=32), nullable=False),
        sa.Column("status", sa.String(length=16), nullable=False),
        sa.Column("amount_cents", sa.Integer(), nullable=True),
        sa.Column("currency", sa.String(length=3), nullable=False),
        sa.Column("locale", sa.String(length=8), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_index("ix_reservations_user_id", "reservations", ["user_id"])
    op.create_index(
        "uq_reservations_active",
        "reservations",
        ["event_id", "user_id"],
        unique=True,
        postgresql_where=sa.text("status IN ('reserved','paid')"),
    )


def downgrade() -> None:
    op.drop_table("reservations")
    op.drop_index("ix_orders_payout_id", table_name="orders")
    op.drop_constraint("fk_orders_payout_id", "orders", type_="foreignkey")
    op.drop_column("orders", "payout_id")
    op.drop_column("orders", "event_ends_at")
    op.drop_table("ticket_payouts")
    for column in ("ticket_fee_on_top", "ticket_commission_bps", "ticket_url", "ticket_mode"):
        op.drop_column("events", column)
