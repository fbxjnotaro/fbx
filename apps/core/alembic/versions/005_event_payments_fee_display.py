"""event payments + business fee display mode

Revision ID: 005
Revises: 004
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "005"
down_revision: Union[str, None] = "004"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "businesses",
        sa.Column(
            "event_fee_display_mode",
            sa.String(length=16),
            nullable=False,
            server_default="included",
        ),
    )
    op.create_table(
        "event_payments",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("event_id", sa.String(length=128), nullable=False),
        sa.Column("business_id", sa.Uuid(), nullable=False),
        sa.Column("buyer_id", sa.String(length=128), nullable=False),
        sa.Column("owner_id", sa.String(length=128), nullable=False),
        sa.Column("list_price_cents", sa.Integer(), nullable=False),
        sa.Column("fee_cents", sa.Integer(), nullable=False),
        sa.Column("customer_total_cents", sa.Integer(), nullable=False),
        sa.Column("stripe_session_id", sa.String(length=255), nullable=False),
        sa.Column("status", sa.String(length=32), nullable=False, server_default="paid"),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("(CURRENT_TIMESTAMP)"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(["business_id"], ["businesses.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_event_payments_event_id", "event_payments", ["event_id"])
    op.create_index("ix_event_payments_stripe_session_id", "event_payments", ["stripe_session_id"])


def downgrade() -> None:
    op.drop_index("ix_event_payments_stripe_session_id", table_name="event_payments")
    op.drop_index("ix_event_payments_event_id", table_name="event_payments")
    op.drop_table("event_payments")
    op.drop_column("businesses", "event_fee_display_mode")
