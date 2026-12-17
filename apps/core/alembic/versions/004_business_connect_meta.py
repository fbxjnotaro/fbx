"""business connect metadata for embedded onboarding

Revision ID: 004
Revises: 003
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "004"
down_revision: Union[str, None] = "003"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column("businesses", sa.Column("country", sa.String(length=2), nullable=True))
    op.add_column("businesses", sa.Column("entity_type", sa.String(length=32), nullable=True))
    op.add_column(
        "businesses",
        sa.Column(
            "connect_onboarding_mode",
            sa.String(length=16),
            nullable=False,
            server_default="embedded",
        ),
    )
    op.add_column(
        "businesses",
        sa.Column("connect_wizard_step", sa.Integer(), nullable=False, server_default="0"),
    )


def downgrade() -> None:
    op.drop_column("businesses", "connect_wizard_step")
    op.drop_column("businesses", "connect_onboarding_mode")
    op.drop_column("businesses", "entity_type")
    op.drop_column("businesses", "country")
