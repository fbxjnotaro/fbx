from __future__ import annotations

import hashlib
import math
from dataclasses import dataclass
from datetime import date, datetime, tzinfo
from enum import StrEnum
from typing import Literal
from zoneinfo import ZoneInfo

EVENT_COLUMNS: tuple[str, ...] = (
    "external_id",
    "source_locale",
    "title",
    "description",
    "location",
    "latitude",
    "longitude",
    "from_datetime",
    "to_datetime",
    "timezone",
    "is_all_day",
    "price_cents",
    "currency",
    "member_limit",
    "is_public",
    "kind",
    "tags",
    "free_entry",
    "free_food",
    "free_drink",
    "free_offer",
    "source_name",
    "source_url",
    "organizer_email",
    "commission_bps",
    "recurrence_rule",
    "active",
)

RAPPERSWIL = (47.2267, 8.8184)
RADIUS_KM = 30.0
WINDOW_START = date(2027, 1, 1)
WINDOW_END = date(2027, 3, 1)
_EARTH_RADIUS_KM = 6371.0088
_MAX_TITLE = 255

_TEXT_COLUMNS = frozenset(
    {
        "title",
        "description",
        "location",
        "tags",
        "free_offer",
        "source_name",
        "source_url",
        "organizer_email",
        "recurrence_rule",
    }
)
_FORMULA_PREFIXES = ("=", "+", "-", "@")


@dataclass(frozen=True, kw_only=True)
class SourceEvent:
    """None means the source does not say. Adapters must not fill it in."""

    source_id: str
    source_url: str
    source_name: str
    source_locale: Literal["en", "de", "fr", "it", "es"]
    title: str
    from_datetime: datetime | None
    to_datetime: datetime | None
    price_cents: int | None
    latitude: float | None
    longitude: float | None
    description: str = ""
    location: str = ""
    timezone: str = "Europe/Zurich"
    currency: str = "CHF"
    kind: Literal["sport", "wellness", "community"] | None = None
    tags: tuple[str, ...] = ()
    free_entry: bool | None = None
    free_food: bool | None = None
    free_drink: bool | None = None
    free_offer: str = ""
    is_all_day: bool = False
    member_limit: int | None = None
    organizer_email: str | None = None
    recurrence_rule: str = ""


class Reason(StrEnum):
    MISSING_SOURCE_ID = "missing_source_id"
    INVALID_SOURCE_URL = "invalid_source_url"
    MISSING_TITLE = "missing_title"
    TITLE_TOO_LONG = "title_too_long"
    MISSING_START = "missing_from_datetime"
    MISSING_END = "missing_to_datetime"
    END_NOT_AFTER_START = "end_not_after_start"
    UNKNOWN_PRICE = "unknown_price"
    FREE_ENTRY_WITH_PRICE = "free_entry_with_price"
    MISSING_COORDINATES = "missing_coordinates"
    INVALID_COORDINATES = "invalid_coordinates"
    OUTSIDE_WINDOW = "outside_window"
    OUTSIDE_RADIUS = "outside_radius"
    OUTSIDE_INTEREST = "outside_interest"
    DUPLICATE = "duplicate"


@dataclass(frozen=True)
class EventRow:
    external_id: str
    start: datetime
    end: datetime
    price_cents: int
    latitude: float
    longitude: float
    event: SourceEvent

    def cells(self) -> list[str]:
        event = self.event
        values = {
            "external_id": self.external_id,
            "source_locale": event.source_locale,
            "title": event.title,
            "description": event.description,
            "location": event.location,
            "latitude": str(self.latitude),
            "longitude": str(self.longitude),
            "from_datetime": self.start.replace(tzinfo=None).isoformat(timespec="minutes"),
            "to_datetime": self.end.replace(tzinfo=None).isoformat(timespec="minutes"),
            "timezone": event.timezone,
            "is_all_day": _flag(event.is_all_day),
            "price_cents": str(self.price_cents),
            "currency": event.currency,
            "member_limit": "" if event.member_limit is None else str(event.member_limit),
            "is_public": "1",
            "kind": event.kind or "",
            "tags": ";".join(event.tags),
            "free_entry": _flag(event.free_entry),
            "free_food": _flag(event.free_food),
            "free_drink": _flag(event.free_drink),
            "free_offer": event.free_offer,
            "source_name": event.source_name,
            "source_url": event.source_url,
            "organizer_email": event.organizer_email or "",
            "commission_bps": "",
            "recurrence_rule": event.recurrence_rule,
            "active": "1",
        }
        return [_neutralize(values[c]) if c in _TEXT_COLUMNS else values[c] for c in EVENT_COLUMNS]


@dataclass(frozen=True)
class Accepted:
    row: EventRow


@dataclass(frozen=True)
class Rejected:
    reason: Reason


Decision = Accepted | Rejected


def of_interest(event: SourceEvent) -> bool:
    return event.free_food is True or event.free_drink is True or event.kind in {"sport", "wellness"}


def external_id(source_id: str) -> str:
    return hashlib.sha256(source_id.encode()).hexdigest()[:32]


def decide(event: SourceEvent) -> Decision:
    if not event.source_id.strip():
        return Rejected(Reason.MISSING_SOURCE_ID)
    if not event.source_url.startswith(("http://", "https://")):
        return Rejected(Reason.INVALID_SOURCE_URL)
    if not event.title.strip():
        return Rejected(Reason.MISSING_TITLE)
    if len(event.title) > _MAX_TITLE:
        return Rejected(Reason.TITLE_TOO_LONG)
    if event.from_datetime is None:
        return Rejected(Reason.MISSING_START)
    if event.to_datetime is None:
        return Rejected(Reason.MISSING_END)
    zone = ZoneInfo(event.timezone)
    start, end = _in_zone(event.from_datetime, zone), _in_zone(event.to_datetime, zone)
    if end <= start:
        return Rejected(Reason.END_NOT_AFTER_START)
    if event.price_cents is None:
        return Rejected(Reason.UNKNOWN_PRICE)
    if event.free_entry and event.price_cents > 0:
        return Rejected(Reason.FREE_ENTRY_WITH_PRICE)
    if event.latitude is None or event.longitude is None:
        return Rejected(Reason.MISSING_COORDINATES)
    if not (-90 <= event.latitude <= 90 and -180 <= event.longitude <= 180):
        return Rejected(Reason.INVALID_COORDINATES)
    if not WINDOW_START <= start.date() < WINDOW_END:
        return Rejected(Reason.OUTSIDE_WINDOW)
    if _km_from_rapperswil(event.latitude, event.longitude) > RADIUS_KM:
        return Rejected(Reason.OUTSIDE_RADIUS)
    if not of_interest(event):
        return Rejected(Reason.OUTSIDE_INTEREST)
    return Accepted(
        EventRow(
            external_id=external_id(event.source_id),
            start=start,
            end=end,
            price_cents=event.price_cents,
            latitude=event.latitude,
            longitude=event.longitude,
            event=event,
        )
    )


def _in_zone(value: datetime, zone: tzinfo) -> datetime:
    local = value.astimezone(zone) if value.tzinfo else value.replace(tzinfo=zone)
    return local.replace(second=0, microsecond=0)


def _km_from_rapperswil(latitude: float, longitude: float) -> float:
    lat0, lon0 = map(math.radians, RAPPERSWIL)
    lat1, lon1 = math.radians(latitude), math.radians(longitude)
    a = math.sin((lat1 - lat0) / 2) ** 2 + math.cos(lat0) * math.cos(lat1) * math.sin((lon1 - lon0) / 2) ** 2
    return 2 * _EARTH_RADIUS_KM * math.asin(math.sqrt(a))


def _flag(value: bool | None) -> str:
    return "" if value is None else "1" if value else "0"


def _neutralize(text: str) -> str:
    return "'" + text if text.lstrip().startswith(_FORMULA_PREFIXES) else text
