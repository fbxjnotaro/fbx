"""fbx Plus: free offer field, subscriptions and sent e-mails

Revision ID: 011
Revises: 010
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

from fbx_platform.free_offer import split_offer, stated_kinds

revision: str = "011"
down_revision: Union[str, None] = "010"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

_events = sa.table(
    "events",
    sa.column("id", sa.Uuid()),
    sa.column("name", sa.String()),
    sa.column("description", sa.Text()),
    sa.column("source", sa.String()),
    sa.column("free_food", sa.Boolean()),
    sa.column("free_drink", sa.Boolean()),
    sa.column("free_offer", sa.Text()),
    sa.column("plus_announced_at", sa.DateTime(timezone=True)),
)
_translations = sa.table(
    "event_translations",
    sa.column("event_id", sa.Uuid()),
    sa.column("locale", sa.String()),
    sa.column("description", sa.Text()),
)


def upgrade() -> None:
    op.add_column("users", sa.Column("plus_customer_id", sa.String(length=255), nullable=True))
    op.add_column(
        "events", sa.Column("free_offer", sa.Text(), nullable=False, server_default="")
    )
    op.add_column(
        "events", sa.Column("plus_announced_at", sa.DateTime(timezone=True), nullable=True)
    )
    op.create_table(
        "plus_subscriptions",
        sa.Column("stripe_subscription_id", sa.String(length=255), primary_key=True),
        sa.Column("user_id", sa.String(length=128), nullable=False),
        sa.Column("interval", sa.String(length=16), nullable=False),
        sa.Column("status", sa.String(length=32), nullable=False),
        sa.Column("current_period_end", sa.DateTime(timezone=True), nullable=True),
        sa.Column("cancel_at_period_end", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
    )
    op.create_index("ix_plus_subscriptions_user_id", "plus_subscriptions", ["user_id"])
    op.create_table(
        "plus_notices",
        sa.Column("key", sa.String(length=255), primary_key=True),
        sa.Column("sent_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )

    # Members hear about events that arrive from now on, not about the whole map.
    op.execute(_events.update().values(plus_announced_at=sa.func.now()))
    _move_offers_out_of_imported_descriptions()


def _move_offers_out_of_imported_descriptions() -> None:
    connection = op.get_bind()
    imported = connection.execute(
        sa.select(_events.c.id, _events.c.name, _events.c.description).where(
            _events.c.source != "user"
        )
    ).all()
    for event_id, name, description in imported:
        split = split_offer(description)
        stated = split.kinds | stated_kinds(name)
        connection.execute(
            _events.update()
            .where(_events.c.id == event_id)
            .values(
                description=split.public,
                free_offer=split.offer or (name if stated else ""),
                free_food="food" in stated,
                free_drink="drink" in stated,
            )
        )
        for locale, translated in connection.execute(
            sa.select(_translations.c.locale, _translations.c.description).where(
                _translations.c.event_id == event_id
            )
        ).all():
            connection.execute(
                _translations.update()
                .where(_translations.c.event_id == event_id, _translations.c.locale == locale)
                .values(description=split_offer(translated).public)
            )


def downgrade() -> None:
    op.execute(
        _events.update()
        .where(_events.c.source != "user", _events.c.free_offer != "", _events.c.free_offer != _events.c.name)
        .values(description=sa.func.trim(_events.c.description + " " + _events.c.free_offer))
    )
    op.drop_table("plus_notices")
    op.drop_index("ix_plus_subscriptions_user_id", table_name="plus_subscriptions")
    op.drop_table("plus_subscriptions")
    op.drop_column("events", "plus_announced_at")
    op.drop_column("events", "free_offer")
    op.drop_column("users", "plus_customer_id")
