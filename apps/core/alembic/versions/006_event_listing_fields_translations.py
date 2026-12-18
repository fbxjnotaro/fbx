"""event listing fields + event_translations

Revision ID: 006
Revises: 1b27d98e3fc0
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "006"
down_revision: Union[str, None] = "1b27d98e3fc0"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

_FLAGS = ("free_entry", "free_food", "free_drink")


def upgrade() -> None:
    op.add_column("events", sa.Column("external_id", sa.String(length=64), nullable=True))
    op.add_column("events", sa.Column("business_id", sa.Uuid(), nullable=True))
    op.add_column(
        "events",
        sa.Column("timezone", sa.String(length=64), nullable=False, server_default="UTC"),
    )
    op.add_column(
        "events", sa.Column("price_cents", sa.Integer(), nullable=False, server_default="0")
    )
    op.add_column(
        "events",
        sa.Column("currency", sa.String(length=3), nullable=False, server_default="CHF"),
    )
    op.add_column("events", sa.Column("tags", sa.JSON(), nullable=False, server_default="[]"))
    for flag in _FLAGS:
        op.add_column(
            "events", sa.Column(flag, sa.Boolean(), nullable=False, server_default=sa.false())
        )
    op.add_column("events", sa.Column("kind", sa.String(length=32), nullable=True))
    op.add_column(
        "events",
        sa.Column("source", sa.String(length=32), nullable=False, server_default="user"),
    )
    op.add_column("events", sa.Column("source_name", sa.String(length=255), nullable=True))
    op.add_column("events", sa.Column("source_url", sa.String(length=2048), nullable=True))
    op.add_column("events", sa.Column("organizer_email", sa.String(length=320), nullable=True))
    op.add_column(
        "events",
        sa.Column("status", sa.String(length=32), nullable=False, server_default="draft"),
    )
    op.add_column(
        "events",
        sa.Column("source_locale", sa.String(length=8), nullable=False, server_default="en"),
    )
    op.add_column(
        "events",
        sa.Column("listing_credits_spent", sa.Integer(), nullable=False, server_default="0"),
    )
    op.add_column(
        "events", sa.Column("commission_bps", sa.Integer(), nullable=False, server_default="0")
    )
    op.create_foreign_key(
        "fk_events_business_id",
        "events",
        "businesses",
        ["business_id"],
        ["id"],
        ondelete="SET NULL",
    )
    op.create_unique_constraint(
        "uq_events_owner_external_id", "events", ["owner_id", "external_id"]
    )

    op.create_table(
        "event_translations",
        sa.Column("event_id", sa.Uuid(), nullable=False),
        sa.Column("locale", sa.String(length=8), nullable=False),
        sa.Column("title", sa.String(length=255), nullable=False),
        sa.Column("description", sa.Text(), nullable=False, server_default=""),
        sa.Column("translation_status", sa.String(length=32), nullable=False),
        sa.ForeignKeyConstraint(["event_id"], ["events.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("event_id", "locale"),
    )

    # Only pinned rows reached the map before; keep exactly those visible.
    op.execute(
        "UPDATE events SET price_cents = ROUND(price * 100), free_entry = (price = 0)"
    )
    op.execute(
        "UPDATE events SET status = 'published' "
        "WHERE latitude IS NOT NULL AND longitude IS NOT NULL"
    )
    op.execute(
        "INSERT INTO event_translations (event_id, locale, title, description, translation_status) "
        "SELECT id, 'en', name, description, 'source' FROM events"
    )


def downgrade() -> None:
    op.drop_table("event_translations")
    op.drop_constraint("uq_events_owner_external_id", "events", type_="unique")
    op.drop_constraint("fk_events_business_id", "events", type_="foreignkey")
    for column in (
        "commission_bps",
        "listing_credits_spent",
        "source_locale",
        "status",
        "organizer_email",
        "source_url",
        "source_name",
        "source",
        "kind",
        *_FLAGS,
        "tags",
        "currency",
        "price_cents",
        "timezone",
        "business_id",
        "external_id",
    ):
        op.drop_column("events", column)
