"""fbx Plus: prices, who has it, who sees the free food and drink, and where it is on sale."""

from __future__ import annotations

from datetime import datetime, timedelta
from typing import NamedTuple

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session
from sqlalchemy.sql.elements import ColumnElement

from fbx_platform.config import get_settings
from fbx_platform.distance import distance_km
from fbx_platform.event_expiry import as_utc, still_on_map_clause, utc_now
from fbx_platform.free_offer import stated_kinds
from fbx_platform.models import Event, EventStatus, PlusSubscription, User, UserRole

CURRENCY = "CHF"
PRICE_CENTS = {"month": 490, "year": 3900}
MINIMUM_EVENTS = 8
ZONE_RADIUS_KM = 50
COUNT_DAYS = 30
OFFER_FLAGS = ("free_food", "free_drink")

_PAID = {"active", "trialing"}
_UNPAID = {"past_due", "unpaid"}


def is_active(subscription: PlusSubscription, now: datetime | None = None) -> bool:
    if subscription.status not in _PAID:
        return False
    end = subscription.current_period_end
    return not (subscription.cancel_at_period_end and end and as_utc(end) <= (now or utc_now()))


def is_payment_failed(subscription: PlusSubscription) -> bool:
    return subscription.status in _UNPAID


def current_subscription(db: Session, user_id: str) -> PlusSubscription | None:
    """The subscription the member manages: a paid one, else one whose renewal failed."""
    rows = db.scalars(
        select(PlusSubscription)
        .where(PlusSubscription.user_id == user_id)
        .order_by(PlusSubscription.created_at.desc())
    ).all()
    return next(
        (row for row in rows if is_active(row)),
        next((row for row in rows if is_payment_failed(row)), None),
    )


def sees_offers(db: Session, user: User | None) -> bool:
    """Admin and Plus see every offer. Owners also see their own, which `offer_visible` adds.
    While fbx Plus is switched off, everyone sees them."""
    if not get_settings().plus_enabled:
        return True
    if user is None:
        return False
    if user.role == UserRole.admin:
        return True
    subscription = current_subscription(db, user.id)
    return subscription is not None and is_active(subscription)


def offer_visible(event: Event, user: User | None, sees_all: bool) -> bool:
    return sees_all or (user is not None and event.owner_id == user.id)


def visible_tags(event: Event, sees_offer: bool) -> list[str]:
    return event.tags if sees_offer else [tag for tag in event.tags if not stated_kinds(tag)]


class MapTotals(NamedTuple):
    free_entry: int
    free_offer: int


def _on_map(now: datetime) -> tuple[ColumnElement[bool], ...]:
    return (
        Event.status == EventStatus.published,
        Event.is_public.is_(True),
        Event.latitude.isnot(None),
        Event.longitude.isnot(None),
        still_on_map_clause(now),
    )


def _has_offer() -> ColumnElement[bool]:
    return or_(Event.free_food.is_(True), Event.free_drink.is_(True))


def offers_on_map(now: datetime) -> tuple[ColumnElement[bool], ...]:
    return (*_on_map(now), _has_offer())


def count_totals(db: Session, now: datetime | None = None) -> MapTotals:
    """Everywhere and with no end date. Each date of an event counts, as on the map and in `count_offers`."""
    row = db.execute(
        select(
            func.count().filter(Event.free_entry.is_(True)),
            func.count().filter(_has_offer()),
        ).where(*_on_map(now or utc_now()))
    ).one()
    return MapTotals(*row)


def _soon_offers(now: datetime) -> tuple[ColumnElement[bool], ...]:
    return (*offers_on_map(now), Event.starts_at <= now + timedelta(days=COUNT_DAYS))


def sale_open(db: Session, now: datetime | None = None) -> bool:
    """fbx Plus is on sale for everyone once fbx as a whole has enough offers coming up."""
    soon = db.scalar(select(func.count()).select_from(Event).where(*_soon_offers(now or utc_now())))
    return soon >= MINIMUM_EVENTS


def in_zone(event_lat: float, event_lng: float, lat: float, lng: float) -> bool:
    return distance_km(float(event_lat), float(event_lng), lat, lng) <= ZONE_RADIUS_KM


def count_offers(db: Session, lat: float, lng: float, now: datetime | None = None) -> int:
    """One number for a rounded point, so moving the map a little does not single out an event."""
    now = now or utc_now()
    lat, lng = round(lat, 1), round(lng, 1)
    points = db.execute(
        select(Event.latitude, Event.longitude).where(*_soon_offers(now))
    ).all()
    return sum(in_zone(event_lat, event_lng, lat, lng) for event_lat, event_lng in points)
