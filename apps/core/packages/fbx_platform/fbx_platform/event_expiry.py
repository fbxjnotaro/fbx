"""Hide and archive published events after they end."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from zoneinfo import ZoneInfo

from sqlalchemy import and_, or_, update
from sqlalchemy.orm import Session
from sqlalchemy.sql.elements import ColumnElement

from fbx_platform.models import Event, EventStatus


def utc_now() -> datetime:
    return datetime.now(UTC)


def as_utc(value: datetime) -> datetime:
    """SQLite drops tzinfo; stored datetimes are UTC."""
    if value.tzinfo is None:
        return value.replace(tzinfo=UTC)
    return value.astimezone(UTC)


_ALL_DAY = {
    "de": "Ganztägig",
    "en": "All day",
    "fr": "Toute la journée",
    "it": "Tutto il giorno",
    "es": "Todo el día",
}


def _local_times(event: Event) -> tuple[datetime, datetime]:
    zone = ZoneInfo(event.timezone)
    return as_utc(event.starts_at).astimezone(zone), as_utc(event.ends_at).astimezone(zone)


def all_day_label(event: Event, locale: str) -> str:
    """"All day · 09:00 – 18:00". From midnight to midnight means that no hours were given."""
    starts, ends = _local_times(event)
    label = _ALL_DAY.get(locale, _ALL_DAY["en"])
    if f"{starts:%H:%M}" == "00:00" and f"{ends:%H:%M}" in ("00:00", "23:59"):
        return label
    return f"{label} · {starts:%H:%M} – {ends:%H:%M}"


def event_when(event: Event, locale: str) -> str:
    """Date and hours for e-mails, in the event's own zone."""
    starts, ends = _local_times(event)
    if not event.is_all_day:
        return f"{starts:%Y-%m-%d %H:%M}"
    first = starts.date()
    # A midnight end does not reach into the next day.
    last = max(first, (ends - timedelta(microseconds=1)).date())
    days = f"{first}" if last == first else f"{first} – {last}"
    return f"{days} · {all_day_label(event, locale)}"


def event_end_at(event: Event) -> datetime:
    """When the event leaves the map. Missing ends_at uses starts_at."""
    end = event.ends_at if event.ends_at is not None else event.starts_at
    return as_utc(end)


def event_has_ended(event: Event, now: datetime | None = None) -> bool:
    return event_end_at(event) <= as_utc(now or utc_now())


def event_is_on_map(event: Event, now: datetime | None = None) -> bool:
    return (
        event.is_public
        and event.status == EventStatus.published
        and event.latitude is not None
        and event.longitude is not None
        and not event_has_ended(event, now)
    )


def event_has_page(event: Event) -> bool:
    """Whether anyone with the link may open it. The link keeps working after the event."""
    return (
        event.is_public
        and event.latitude is not None
        and event.longitude is not None
        and (
            event.status == EventStatus.published
            or (event.status == EventStatus.archived and event.expired_at is not None)
        )
    )


def _ended_clause(now: datetime) -> ColumnElement[bool]:
    now = as_utc(now)
    return or_(
        and_(Event.ends_at.isnot(None), Event.ends_at <= now),
        and_(Event.ends_at.is_(None), Event.starts_at <= now),
    )


def still_on_map_clause(now: datetime) -> ColumnElement[bool]:
    """Published map search: keep rows whose end is still in the future."""
    now = as_utc(now)
    return or_(
        and_(Event.ends_at.isnot(None), Event.ends_at > now),
        and_(Event.ends_at.is_(None), Event.starts_at > now),
    )


def archive_ended_published_events(db: Session, now: datetime | None = None) -> int:
    """Set every published event whose end is past to archived. Returns the row count."""
    now = as_utc(now or utc_now())
    result = db.execute(
        update(Event)
        .where(
            Event.status == EventStatus.published,
            _ended_clause(now),
        )
        .values(status=EventStatus.archived, expired_at=now)
    )
    db.commit()
    return int(result.rowcount or 0)
