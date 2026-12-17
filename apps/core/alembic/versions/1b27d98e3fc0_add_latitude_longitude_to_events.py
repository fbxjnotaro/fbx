"""add_latitude_longitude_to_events

Revision ID: 1b27d98e3fc0
Revises: 005
Create Date: 2026-11-25 16:27:06.565069

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '1b27d98e3fc0'
down_revision: Union[str, None] = '005'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column('events', sa.Column('latitude', sa.Numeric(precision=10, scale=7), nullable=True))
    op.add_column('events', sa.Column('longitude', sa.Numeric(precision=10, scale=7), nullable=True))
    op.create_index('ix_events_lat_lng', 'events', ['latitude', 'longitude'])


def downgrade() -> None:
    op.drop_index('ix_events_lat_lng', table_name='events')
    op.drop_column('events', 'longitude')
    op.drop_column('events', 'latitude')
