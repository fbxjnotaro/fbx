"""Events may have an unknown price

Stored prices stay as they are. New and re-imported events write NULL when no price is given.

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

_COLUMNS = (("price", sa.Numeric(precision=12, scale=2)), ("price_cents", sa.Integer()))


def upgrade() -> None:
    for name, type_ in _COLUMNS:
        op.alter_column("events", name, existing_type=type_, nullable=True, server_default=None)


def downgrade() -> None:
    for name, type_ in _COLUMNS:
        op.execute(f"UPDATE events SET {name} = 0 WHERE {name} IS NULL")
        op.alter_column("events", name, existing_type=type_, nullable=False, server_default="0")
