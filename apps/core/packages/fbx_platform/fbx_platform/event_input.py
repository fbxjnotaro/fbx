from __future__ import annotations

import re
from collections.abc import Mapping
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from pydantic import (
    AliasChoices,
    BaseModel,
    Field,
    ValidationError,
    ValidationInfo,
    field_validator,
    model_validator,
)

from fbx_platform.free_offer import mentioned_kinds, split_offer, stated_kinds
from fbx_platform.locales import SUPPORTED_LOCALES
from fbx_platform.models import Event, EventKind, EventStatus, EventTranslation, TranslationStatus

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

_FIELD_FOR_ALIAS: dict[str, str] = {
    "name": "title",
    "starts_at": "from_datetime",
    "ends_at": "to_datetime",
    "price": "price_cents",
    "active": "status",
}

_COLUMN_OF: dict[str, str] = {
    "title": "name",
    "from_datetime": "starts_at",
    "to_datetime": "ends_at",
}

_NO_OFFER_PHRASE = "Put the sentence that says it is free or offered in free_offer"

_EXTERNAL_ID = re.compile(r"[A-Za-z0-9_-]{1,64}")
_EMAIL = re.compile(r"[^@\s]+@[^@\s]+\.[^@\s]+")


@dataclass(frozen=True)
class RowError:
    row: int | None
    field: str | None
    message: str


class EventInputError(Exception):
    def __init__(self, errors: list[RowError]) -> None:
        super().__init__(f"{len(errors)} invalid event field(s)")
        self.errors = errors


class EventInput(BaseModel):
    """Field order matters: validators read earlier fields from `info.data`."""

    external_id: str | None = None
    source_locale: str = "en"
    title: str = Field(min_length=1, max_length=255, validation_alias=AliasChoices("title", "name"))
    description: str = ""
    location: str = ""
    timezone: str = "UTC"
    from_datetime: datetime = Field(validation_alias=AliasChoices("from_datetime", "starts_at"))
    to_datetime: datetime = Field(validation_alias=AliasChoices("to_datetime", "ends_at"))
    is_all_day: bool = False
    price: float | None = Field(default=None, ge=0)
    # None means the price is unknown. Only a stated 0 is free.
    price_cents: int | None = Field(default=None, ge=0, validate_default=True)
    currency: str = "CHF"
    member_limit: int = Field(default=0, ge=0)
    is_public: bool = True
    kind: EventKind | None = None
    tags: list[str] = Field(default_factory=list)
    free_entry: bool = Field(default=None, validate_default=True)
    free_food: bool = False
    free_drink: bool = False
    free_offer: str = ""
    source_name: str | None = Field(default=None, max_length=255)
    source_url: str | None = Field(default=None, max_length=2048)
    organizer_email: str | None = Field(default=None, max_length=320)
    commission_bps: int = Field(default=0, ge=0, le=10_000)
    recurrence_rule: str = ""
    color: int | None = None
    active: bool | None = None
    status: EventStatus = Field(default=None, validate_default=True)
    latitude: float | None = Field(default=None, ge=-90, le=90, validate_default=True)
    longitude: float | None = Field(default=None, ge=-180, le=180, validate_default=True)

    @field_validator("external_id")
    @classmethod
    def _external_id_format(cls, value: str | None) -> str | None:
        if value is not None and not _EXTERNAL_ID.fullmatch(value):
            raise ValueError("Use 1-64 letters, digits, '-' or '_'")
        return value

    @field_validator("source_locale")
    @classmethod
    def _supported_locale(cls, value: str) -> str:
        value = value.strip().lower()
        if value not in SUPPORTED_LOCALES:
            raise ValueError(f"Use one of: {', '.join(SUPPORTED_LOCALES)}")
        return value

    @field_validator("timezone")
    @classmethod
    def _known_timezone(cls, value: str) -> str:
        try:
            ZoneInfo(value)
        except (ZoneInfoNotFoundError, ValueError):
            raise ValueError("Use an IANA timezone such as Europe/Zurich") from None
        return value

    @field_validator("from_datetime", "to_datetime")
    @classmethod
    def _to_utc(cls, value: datetime, info: ValidationInfo) -> datetime:
        if value.tzinfo is None:
            value = value.replace(tzinfo=ZoneInfo(info.data.get("timezone", "UTC")))
        value = value.astimezone(UTC)
        starts = info.data.get("from_datetime")
        if info.field_name == "to_datetime" and starts is not None and value <= starts:
            raise ValueError("Must be after from_datetime")
        return value

    @field_validator("price_cents", mode="before")
    @classmethod
    def _cents_from_price(cls, value: Any, info: ValidationInfo) -> Any:
        if value is None:
            price = info.data.get("price")
            return round(price * 100) if price is not None else None
        return value

    @field_validator("currency")
    @classmethod
    def _currency_code(cls, value: str) -> str:
        if not re.fullmatch(r"[A-Za-z]{3}", value):
            raise ValueError("Use a 3-letter currency code such as CHF")
        return value.upper()

    @field_validator("tags", mode="before")
    @classmethod
    def _split_tags(cls, value: Any) -> Any:
        return re.split(r"[;,]", value) if isinstance(value, str) else value

    @field_validator("tags")
    @classmethod
    def _normalize_tags(cls, value: list[str]) -> list[str]:
        return list(dict.fromkeys(tag.strip().lower() for tag in value if tag.strip()))

    @field_validator("free_entry", mode="before")
    @classmethod
    def _free_when_no_price(cls, value: Any, info: ValidationInfo) -> Any:
        return info.data.get("price_cents") == 0 if value is None else value

    @field_validator("free_entry")
    @classmethod
    def _free_entry_has_no_price(cls, value: bool, info: ValidationInfo) -> bool:
        if value and (info.data.get("price_cents") or 0) > 0:
            raise ValueError("Free entry needs price_cents 0")
        return value

    @field_validator("free_offer")
    @classmethod
    def _offer_names_what_is_free(cls, value: str, info: ValidationInfo) -> str:
        value = value.strip()
        if value and not (info.data.get("free_food") or info.data.get("free_drink")):
            raise ValueError("Set free_food or free_drink too")
        return value

    @field_validator("source_url")
    @classmethod
    def _http_url(cls, value: str | None) -> str | None:
        if value is not None and not value.startswith(("http://", "https://")):
            raise ValueError("Use a full http(s):// link")
        return value

    @field_validator("organizer_email")
    @classmethod
    def _email(cls, value: str | None) -> str | None:
        if value is not None and not _EMAIL.fullmatch(value):
            raise ValueError("Use a valid email address")
        return value

    @field_validator("status", mode="before")
    @classmethod
    def _status_from_active(cls, value: Any, info: ValidationInfo) -> Any:
        if value is None:
            return EventStatus.published if info.data.get("active") else EventStatus.draft
        return value

    @field_validator("status")
    @classmethod
    def _status_matches_active(cls, value: EventStatus, info: ValidationInfo) -> EventStatus:
        active = info.data.get("active")
        if active is not None and active != (value == EventStatus.published):
            raise ValueError("Conflicts with active; send only one of them")
        return value

    @field_validator("latitude", "longitude")
    @classmethod
    def _map_pin(cls, value: float | None, info: ValidationInfo) -> float | None:
        if (
            value is None
            and info.data.get("is_public")
            and info.data.get("status") == EventStatus.published
        ):
            raise ValueError("Required to publish a public event on the map")
        latitude_given = "latitude" in info.data
        if info.field_name == "longitude" and latitude_given and (value is None) != (
            info.data["latitude"] is None
        ):
            raise ValueError("Set latitude and longitude together")
        return value

    @model_validator(mode="after")
    def _stated_free_entry_costs_nothing(self) -> EventInput:
        if self.free_entry and self.price_cents is None:
            self.price_cents = 0
        return self


def parse_event(raw: Any, row: int | None = None) -> EventInput:
    try:
        return EventInput.model_validate(raw)
    except ValidationError as exc:
        raise EventInputError(
            [
                RowError(
                    row=row,
                    field=str(err["loc"][0]) if err["loc"] else None,
                    message=err["msg"].removeprefix("Value error, "),
                )
                for err in exc.errors()
            ]
        ) from None


def settle_imported_offer(data: EventInput, row: int | None = None) -> EventInput:
    """The source page must say the food or drink is free. That phrase leaves the public description."""
    split = split_offer(data.description)
    claimed = {kind for kind in ("food", "drink") if getattr(data, f"free_{kind}")}
    stated = (
        split.kinds
        | stated_kinds(data.title)
        | stated_kinds(data.free_offer)
        | (mentioned_kinds(data.free_offer) & claimed)
    )
    if unproven := claimed - stated:
        raise EventInputError(
            [RowError(row=row, field=f"free_{kind}", message=_NO_OFFER_PHRASE) for kind in sorted(unproven)]
        )
    phrases = [data.free_offer]
    if split.offer and split.offer not in data.free_offer:
        phrases.append(split.offer)
    offer = " ".join(phrase for phrase in phrases if phrase)
    return data.model_copy(
        update={
            "description": split.public,
            "free_offer": offer or (data.title if stated else ""),
            "free_food": "food" in stated,
            "free_drink": "drink" in stated,
        }
    )


def input_from_event(event: Event) -> dict[str, Any]:
    current: dict[str, Any] = {}
    for field in EventInput.model_fields:
        if field in ("price", "active"):
            continue
        value = getattr(event, _COLUMN_OF.get(field, field))
        # SQLite drops tzinfo; stored datetimes are UTC.
        if isinstance(value, datetime) and value.tzinfo is None:
            value = value.replace(tzinfo=UTC)
        current[field] = value
    return current


def merge_patch(current: Mapping[str, Any], patch: Mapping[str, Any]) -> dict[str, Any]:
    merged = dict(current)
    for alias, field in _FIELD_FOR_ALIAS.items():
        if alias in patch and field not in patch:
            merged.pop(field, None)
    clears_price = patch.get("price_cents", patch.get("price", 0)) is None
    if clears_price and "free_entry" not in patch:
        merged.pop("free_entry", None)
    merged.update(patch)
    return merged


def apply_input(event: Event, data: EventInput) -> None:
    for field, value in data.model_dump(exclude={"price", "active"}).items():
        setattr(event, _COLUMN_OF.get(field, field), value)
    if data.status != EventStatus.archived:
        event.expired_at = None
    event.price = None if data.price_cents is None else data.price_cents / 100
    _sync_source_translation(event)


def _demote_stale_source_rows(event: Event) -> EventTranslation | None:
    source = None
    for translation in event.translations:
        if translation.locale == event.source_locale:
            source = translation
        elif translation.translation_status == TranslationStatus.source:
            translation.translation_status = TranslationStatus.human
    return source


def _sync_source_translation(event: Event) -> None:
    source = _demote_stale_source_rows(event)
    if source is None:
        source = EventTranslation(locale=event.source_locale)
        event.translations.append(source)
    source.title = event.name
    source.description = event.description
    source.translation_status = TranslationStatus.source
