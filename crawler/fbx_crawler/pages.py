from __future__ import annotations

import json
import re
from datetime import datetime
from html.parser import HTMLParser
from typing import Any, Literal
from urllib.parse import urlsplit

from fbx_crawler.events import SourceEvent

_LOCALES = {"en", "de", "fr", "it", "es"}
_SPORT = (
    "sport",
    "sports",
    "desporto",
    "lauf",
    "running",
    "fussball",
    "football",
    "soccer",
    "volleyball",
    "tennis",
    "schwimmen",
    "swimming",
    "cycling",
    "radrennen",
    "turnen",
    "ski",
    "wandern",
    "hiking",
)
_WELLNESS = ("wellness", "yoga", "meditation", "pilates", "massage", "spa", "achtsamkeit", "mindfulness")
_FREE_FOOD = (
    "free food",
    "gratis essen",
    "kostenloses essen",
    "gratis verpflegung",
    "comida gratis",
    "comida grátis",
    "nourriture gratuite",
    "cibo gratuito",
)
_FREE_DRINK = (
    "free drink",
    "free drinks",
    "gratis getränk",
    "gratis getraenk",
    "freigetränk",
    "freigetraenk",
    "bebida gratis",
    "bebida grátis",
    "boisson gratuite",
    "bevanda gratuita",
)
_SENTENCE_ENDS = ".!?|•"
_OFFER_CONTEXT = 80
_NEGATIONS = ("kein ", "keine ", "no ", "not ", "ohne ", "sem ", "sans ", "senza ")
_EVENT_TYPES = frozenset(
    name.lower()
    for name in (
        "Event",
        "BusinessEvent",
        "ChildrensEvent",
        "ComedyEvent",
        "CourseInstance",
        "DanceEvent",
        "EducationEvent",
        "EventSeries",
        "ExhibitionEvent",
        "Festival",
        "FoodEvent",
        "Hackathon",
        "LiteraryEvent",
        "MusicEvent",
        "SaleEvent",
        "ScreeningEvent",
        "SocialEvent",
        "SportsEvent",
        "TheaterEvent",
        "VisualArtsEvent",
    )
)


def events_from_page(url: str, html: str) -> list[SourceEvent]:
    locale = _locale(html)
    text = _visible_text(html)
    found: list[SourceEvent] = []
    for index, item in enumerate(_json_ld_events(html)):
        event = _from_ld(url, item, index, locale, text)
        if event is not None:
            found.append(event)
    return found


def _from_ld(
    page_url: str, item: dict[str, Any], index: int, locale: Literal["en", "de", "fr", "it", "es"], page_text: str
) -> SourceEvent | None:
    title = _text(item.get("name"))
    if not title:
        return None
    description = _text(item.get("description"))
    blob = " | ".join(part for part in (title, description, _text(item.get("keywords")), page_text) if part)
    location = item.get("location")
    place, latitude, longitude = _place(location)
    start = _datetime(item.get("startDate"))
    end = _datetime(item.get("endDate"))
    price, currency, free_entry = _price(item)
    source_id = _text(item.get("@id")) or _text(item.get("url")) or f"{page_url}#{index}"
    kind = _kind(blob)
    food, drink = _statement(blob, _FREE_FOOD), _statement(blob, _FREE_DRINK)
    return SourceEvent(
        source_id=f"web:{source_id}",
        source_url=page_url if page_url.startswith(("http://", "https://")) else "",
        source_name=urlsplit(page_url).hostname or "",
        source_locale=locale,
        title=title,
        from_datetime=start,
        to_datetime=end,
        price_cents=price,
        latitude=latitude,
        longitude=longitude,
        description=description,
        location=place,
        currency=currency or "CHF",
        kind=kind,
        free_entry=free_entry,
        free_food=True if food else None,
        free_drink=True if drink else None,
        free_offer=" ".join(dict.fromkeys(phrase for phrase in (food, drink) if phrase)),
        is_all_day=start is not None and start.hour == 0 and start.minute == 0 and "T" not in str(item.get("startDate")),
    )


def _json_ld_events(html: str) -> list[dict[str, Any]]:
    parser = _Scripts()
    parser.feed(html)
    found: list[dict[str, Any]] = []
    for raw in parser.blocks:
        try:
            payload = json.loads(raw)
        except json.JSONDecodeError:
            continue
        found.extend(_walk(payload))
    return found


def _walk(node: Any) -> list[dict[str, Any]]:
    if isinstance(node, list):
        found: list[dict[str, Any]] = []
        for item in node:
            found.extend(_walk(item))
        return found
    if not isinstance(node, dict):
        return []
    types = node.get("@type")
    names = types if isinstance(types, list) else [types]
    found = [node] if any(_is_event_type(name) for name in names if isinstance(name, str)) else []
    if "@graph" in node:
        found.extend(_walk(node["@graph"]))
    return found


def _place(location: Any) -> tuple[str, float | None, float | None]:
    if isinstance(location, list) and location:
        location = location[0]
    if isinstance(location, str):
        return location, None, None
    if not isinstance(location, dict):
        return "", None, None
    name = _text(location.get("name")) or _text(location.get("address"))
    geo = location.get("geo")
    if isinstance(geo, dict):
        return name, _float(geo.get("latitude")), _float(geo.get("longitude"))
    return name, _float(location.get("latitude")), _float(location.get("longitude"))


def _price(item: dict[str, Any]) -> tuple[int | None, str | None, bool | None]:
    offers = item.get("offers")
    if isinstance(offers, list) and offers:
        offers = offers[0]
    free_entry = None
    if item.get("isAccessibleForFree") is True:
        free_entry = True
    elif item.get("isAccessibleForFree") is False:
        free_entry = False
    if not isinstance(offers, dict):
        if free_entry is True:
            return 0, None, True
        return None, None, free_entry
    currency = _text(offers.get("priceCurrency")) or None
    raw = offers.get("price")
    nested = offers.get("offers")
    if (raw is None or raw == "") and nested:
        raw, nested_currency = _single_nested_price(nested)
        currency = nested_currency or currency
    if raw is None or raw == "":
        if free_entry is True:
            return 0, currency, True
        return None, currency, free_entry
    cents = _cents(raw)
    if cents is None:
        return None, currency, free_entry
    if free_entry is None and cents == 0:
        free_entry = True
    if free_entry is None and cents > 0:
        free_entry = False
    return cents, currency, free_entry


def _single_nested_price(nested: Any) -> tuple[Any, str | None]:
    """An AggregateOffer price is known only when every nested offer states the same number."""
    items = nested if isinstance(nested, list) else [nested]
    prices = {_cents(item.get("price")) if isinstance(item, dict) else None for item in items}
    currencies = {_text(item.get("priceCurrency")) for item in items if isinstance(item, dict)} - {""}
    if len(prices) != 1 or None in prices or len(currencies) > 1:
        return None, None
    return prices.pop() / 100, currencies.pop() if currencies else None


def _cents(raw: Any) -> int | None:
    if raw is None or raw == "" or isinstance(raw, bool):
        return None
    try:
        return int(round(float(str(raw).replace(",", ".")) * 100))
    except (ValueError, OverflowError):
        return None


def _is_event_type(name: str) -> bool:
    return name.rsplit("/", 1)[-1].rsplit(":", 1)[-1].lower() in _EVENT_TYPES


def _kind(text: str) -> Literal["sport", "wellness"] | None:
    folded = text.lower()
    if any(re.search(rf"\b{re.escape(word)}\b", folded) for word in _WELLNESS):
        return "wellness"
    if any(re.search(rf"\b{re.escape(word)}\b", folded) for word in _SPORT):
        return "sport"
    return None


def _statement(text: str, phrases: tuple[str, ...]) -> str | None:
    """The sentence that states the offer. The importer asks for it as evidence."""
    flat = " ".join(text.split())
    folded = flat.lower()
    for phrase in phrases:
        index = folded.find(phrase)
        if index < 0:
            continue
        prefix = folded[max(0, index - 12) : index]
        if any(prefix.endswith(negation) for negation in _NEGATIONS):
            continue
        return _sentence_around(flat if len(flat) == len(folded) else folded, index, index + len(phrase))
    return None


def _sentence_around(text: str, start: int, end: int) -> str:
    before = text[max(0, start - _OFFER_CONTEXT) : start]
    after = text[end : end + _OFFER_CONTEXT]
    cut = max(before.rfind(mark) for mark in _SENTENCE_ENDS)
    if cut < 0 and start > _OFFER_CONTEXT:
        cut = before.find(" ")
    stops = [at for mark in _SENTENCE_ENDS if (at := after.find(mark)) >= 0]
    if stops:
        after = after[: min(stops) + 1]
    elif end + _OFFER_CONTEXT < len(text):
        after = after[: max(after.rfind(" "), 0)]
    return (before[cut + 1 :] + text[start:end] + after).strip(" |•")


def _datetime(value: Any) -> datetime | None:
    if not isinstance(value, str) or not value.strip():
        return None
    text = value.strip().replace("Z", "+00:00")
    try:
        return datetime.fromisoformat(text)
    except ValueError:
        return None


def _locale(html: str) -> Literal["en", "de", "fr", "it", "es"]:
    match = re.search(r"<html[^>]*\blang=['\"]?([a-zA-Z]{2})", html)
    if match and match.group(1).lower() in _LOCALES:
        return match.group(1).lower()  # type: ignore[return-value]
    return "de"


def _visible_text(html: str) -> str:
    parser = _Text()
    parser.feed(html)
    return " ".join(parser.parts)


def _text(value: Any) -> str:
    if isinstance(value, str):
        return value.strip()
    if isinstance(value, dict):
        return _text(value.get("name") or value.get("@value"))
    if isinstance(value, list) and value:
        return _text(value[0])
    return ""


def _float(value: Any) -> float | None:
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


class _Scripts(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.blocks: list[str] = []
        self._capture = False
        self._parts: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag == "script" and dict(attrs).get("type", "").lower() == "application/ld+json":
            self._capture = True
            self._parts = []

    def handle_endtag(self, tag: str) -> None:
        if tag == "script" and self._capture:
            self.blocks.append("".join(self._parts))
            self._capture = False

    def handle_data(self, data: str) -> None:
        if self._capture:
            self._parts.append(data)


class _Text(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.parts: list[str] = []
        self._skip = 0

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag in {"script", "style"}:
            self._skip += 1

    def handle_endtag(self, tag: str) -> None:
        if tag in {"script", "style"} and self._skip:
            self._skip -= 1

    def handle_data(self, data: str) -> None:
        if not self._skip and data.strip():
            self.parts.append(data.strip())
