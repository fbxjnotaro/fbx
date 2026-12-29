"""Stripe connected accounts of businesses that sell

Revision ID: 013
Revises: 012
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "013"
down_revision: Union[str, None] = "012"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "connect_sellers",
        sa.Column("business_id", sa.Uuid(), primary_key=True),
        sa.Column("stripe_account_id", sa.String(length=255), nullable=False, unique=True),
        sa.Column("card_payments_status", sa.String(length=32), nullable=False),
        sa.Column("transfers_status", sa.String(length=32), nullable=False),
        sa.Column("requirements_status", sa.String(length=32), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(["business_id"], ["businesses.id"], ondelete="RESTRICT"),
    )


def downgrade() -> None:
    op.drop_table("connect_sellers")
