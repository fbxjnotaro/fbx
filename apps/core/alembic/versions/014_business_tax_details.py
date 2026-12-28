"""Optional tax details of a selling business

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
    op.add_column("businesses", sa.Column("legal_name", sa.String(length=255), nullable=True))
    op.add_column("businesses", sa.Column("street", sa.String(length=255), nullable=True))
    op.add_column("businesses", sa.Column("postal_code", sa.String(length=4), nullable=True))
    op.add_column("businesses", sa.Column("city", sa.String(length=100), nullable=True))
    op.add_column("businesses", sa.Column("uid", sa.String(length=15), nullable=True))
    op.add_column("businesses", sa.Column("vat_rate_bps", sa.Integer(), nullable=True))
    op.create_check_constraint(
        "ck_businesses_vat_details",
        "businesses",
        "vat_rate_bps IS NULL OR (vat_rate_bps BETWEEN 0 AND 10000 AND uid IS NOT NULL"
        " AND legal_name IS NOT NULL AND street IS NOT NULL AND postal_code IS NOT NULL"
        " AND city IS NOT NULL)",
    )


def downgrade() -> None:
    op.drop_constraint("ck_businesses_vat_details", "businesses", type_="check")
    op.drop_column("businesses", "vat_rate_bps")
    op.drop_column("businesses", "uid")
    op.drop_column("businesses", "city")
    op.drop_column("businesses", "postal_code")
    op.drop_column("businesses", "street")
    op.drop_column("businesses", "legal_name")
