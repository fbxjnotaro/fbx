"""coordinates of the profile address

Revision ID: 010
Revises: 009
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "010"
down_revision: Union[str, None] = "009"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "user_profiles",
        sa.Column("location_latitude", sa.Numeric(precision=10, scale=7), nullable=True),
    )
    op.add_column(
        "user_profiles",
        sa.Column("location_longitude", sa.Numeric(precision=10, scale=7), nullable=True),
    )


def downgrade() -> None:
    op.drop_column("user_profiles", "location_longitude")
    op.drop_column("user_profiles", "location_latitude")
