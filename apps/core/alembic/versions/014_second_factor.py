"""Second factor for the seller area

Revision ID: 014
Revises: 013
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "014"
down_revision: Union[str, None] = "013"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "sessions", sa.Column("second_factor_at", sa.DateTime(timezone=True), nullable=True)
    )
    op.create_table(
        "second_factors",
        sa.Column("user_id", sa.String(length=128), primary_key=True),
        sa.Column("secret_encrypted", sa.String(length=255), nullable=False),
        sa.Column("last_step", sa.BigInteger(), nullable=False),
        sa.Column("failed_attempts", sa.Integer(), nullable=False),
        sa.Column("locked_until", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
    )
    op.create_table(
        "second_factor_setups",
        sa.Column("user_id", sa.String(length=128), primary_key=True),
        sa.Column("email_code_hash", sa.String(length=64), nullable=True),
        sa.Column("secret_encrypted", sa.String(length=255), nullable=True),
        sa.Column("failed_attempts", sa.Integer(), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
    )
    op.create_table(
        "second_factor_recovery_codes",
        sa.Column("code_hash", sa.String(length=64), primary_key=True),
        sa.Column("user_id", sa.String(length=128), nullable=False),
        sa.Column("used_at", sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
    )
    op.create_index(
        "ix_second_factor_recovery_codes_user_id", "second_factor_recovery_codes", ["user_id"]
    )


def downgrade() -> None:
    op.drop_table("second_factor_recovery_codes")
    op.drop_table("second_factor_setups")
    op.drop_table("second_factors")
    op.drop_column("sessions", "second_factor_at")
