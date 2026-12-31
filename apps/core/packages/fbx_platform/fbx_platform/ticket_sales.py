"""How an event sells: by card on fbx, by TWINT to the organizer, at the door, or on another site."""

from __future__ import annotations

import re
from collections.abc import Mapping
from typing import Any, NamedTuple
from urllib.parse import parse_qs, urlencode, urlsplit

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from fbx_platform.config import get_settings
from fbx_platform.connect_sellers import connect_ready, selling_business
from fbx_platform.event_expiry import event_has_ended
from fbx_platform.event_input import EventInputError, RowError
from fbx_platform.models import (
    Business,
    ConnectSeller,
    Event,
    EventSource,
    EventStatus,
    Order,
    Reservation,
    TicketMode,
    User,
)

FIELD = "tickets"
MIN_CENTS = 50
# A slip such as 100 percent would leave the seller nothing.
MAX_COMMISSION_BPS = 5000
RESERVABLE = (TicketMode.twint, TicketMode.on_site)
ACTIVE_ORDER = ("pending", "paid")
ACTIVE_RESERVATION = ("reserved", "paid")

_TWINT_TOKEN = re.compile(r"acq\.[A-Za-z0-9_.-]{4,300}")
_HOST = re.compile(r"(?:[a-z0-9-]+\.)+[a-z]{2,}")


class Prices(NamedTuple):
    visitor_cents: int
    commission_cents: int
    seller_cents: int


def sales_open() -> bool:
    """Every way to sell waits for the same go-live, so none is open where Stripe is live."""
    return (get_settings().stripe_secret_key or "").startswith("sk_test_")


def card_ready() -> bool:
    """Card sales also need the sellers' accounts and both webhooks. The other ways do not."""
    return connect_ready() and bool(get_settings().stripe_webhook_secret)


def options(db: Session, user: User) -> dict[str, Any]:
    """What the event form may offer. It says why a card sale is not possible yet."""
    card = "unavailable"
    if card_ready():
        business = selling_business(db, user.id)
        seller = db.get(ConnectSeller, business.id) if business else None
        if seller is None:
            card = "no_account"
        else:
            card = "ready" if takes_cards(seller) else "pending"
    return {"open": sales_open(), "card": card}


def takes_cards(seller: ConnectSeller) -> bool:
    return seller.card_payments_status == "active" and seller.transfers_status == "active"


def prices(event: Event) -> Prices | None:
    """Who pays and gets what for one ticket by card."""
    if event.price_cents is None or event.ticket_commission_bps is None:
        return None
    commission = (event.price_cents * event.ticket_commission_bps + 5000) // 10000
    visitor = event.price_cents + commission if event.ticket_fee_on_top else event.price_cents
    return Prices(visitor, commission, visitor - commission)


def visitor_price_cents(event: Event) -> int | None:
    """The full price. A visitor must never find the commission only at the checkout."""
    if event.ticket_mode == TicketMode.fbx and (split := prices(event)) is not None:
        return split.visitor_cents
    return event.price_cents


def parse_twint_link(value: str) -> str | None:
    """The organizer's payment link from the TWINT Business Portal, without an amount or a purpose."""
    try:
        url = urlsplit(value.strip())
    except ValueError:
        return None
    tokens = parse_qs(url.query).get("tw", [])
    if (
        url.scheme != "https"
        or url.netloc.lower() != "go.twint.ch"
        or not re.fullmatch(r"/1/e/tw/?", url.path)
        or len(tokens) != 1
        or not _TWINT_TOKEN.fullmatch(tokens[0])
    ):
        return None
    return f"https://go.twint.ch/1/e/tw?tw={tokens[0]}"


def twint_pay_url(link: str, amount_cents: int, code: str) -> str:
    query = urlencode({"amount": f"{amount_cents / 100:.2f}", "trxInfo": code})
    return f"{link}&{query}"


def _shop_link(value: str) -> str | None:
    value = value.strip()
    try:
        url = urlsplit(value)
        plain = url.port in (None, 443) and url.username is None and url.password is None
    except ValueError:
        return None
    if (
        url.scheme != "https"
        or not plain
        or not _HOST.fullmatch((url.hostname or "").lower())
        or len(value) > 2048
        or re.search(r"[\s\x00-\x1f\\]", value)
    ):
        return None
    return value


def set_tickets(db: Session, event: Event, body: Mapping[str, Any]) -> None:
    """Apply `tickets` from the event form. A body without that key changes nothing. Null ends the sale."""
    if FIELD not in body:
        return
    raw = body[FIELD]
    event.ticket_mode = None
    event.ticket_url = None
    event.ticket_commission_bps = None
    event.ticket_fee_on_top = False
    event.business_id = None
    if raw is None:
        return
    if not isinstance(raw, dict):
        raise _error(FIELD, "Send an object or null")
    try:
        mode = TicketMode(raw.get("mode"))
    except ValueError:
        raise _error(FIELD, f"Use one of: {', '.join(TicketMode)}") from None
    event.ticket_mode = mode
    if mode == TicketMode.fbx:
        commission = raw.get("commission_bps")
        if not isinstance(commission, int) or isinstance(commission, bool):
            raise _error("commission_bps", "Send the commission in basis points")
        event.ticket_commission_bps = commission
        event.ticket_fee_on_top = raw.get("fee_on_top") is True
        business = selling_business(db, event.owner_id)
        event.business_id = business.id if business else None
    elif mode in (TicketMode.twint, TicketMode.external):
        parse = parse_twint_link if mode == TicketMode.twint else _shop_link
        link = parse(str(raw.get("url") or ""))
        if link is None:
            raise _error(
                "ticket_url",
                "Not a TWINT payment link"
                if mode == TicketMode.twint
                else "Use a full https:// link",
            )
        event.ticket_url = link


def check_tickets(db: Session, event: Event) -> None:
    if errors := problems(db, event):
        raise EventInputError(errors)


def problems(db: Session, event: Event) -> list[RowError]:
    """What keeps this event from selling the chosen way, whenever it is published."""
    mode = event.ticket_mode
    if mode is None:
        return []
    errors: list[RowError] = []

    def add(field: str, message: str) -> None:
        errors.append(RowError(row=None, field=field, message=message))

    if event.source not in (None, EventSource.user):
        add(FIELD, "Only events created on fbx can sell tickets")
    if mode != TicketMode.external and event.recurrence_rule:
        add("recurrence_rule", "Recurring events cannot sell tickets")
    if mode in (TicketMode.fbx, TicketMode.twint):
        if event.currency != "CHF":
            add("currency", "Tickets are sold in CHF")
        if event.price_cents is None or event.price_cents < MIN_CENTS:
            add("price_cents", "Tickets start at CHF 0.50")
    if mode == TicketMode.fbx:
        business = db.get(Business, event.business_id) if event.business_id else None
        if (
            business is None
            or business.owner_id != event.owner_id
            or db.get(ConnectSeller, business.id) is None
        ):
            add(FIELD, "This business cannot sell tickets")
        lowest = get_settings().ticket_commission_bps
        if not lowest <= (event.ticket_commission_bps or 0) <= MAX_COMMISSION_BPS:
            add("commission_bps", f"The commission is {lowest / 100:g} to {MAX_COMMISSION_BPS / 100:g} percent")
    return errors


def is_open(db: Session, event: Event) -> bool:
    """Whether a visitor can act on it now, apart from free places."""
    return (
        event.ticket_mode is not None
        and event.status == EventStatus.published
        and event.is_public
        and not event_has_ended(event)
        and not problems(db, event)
    )


def sold_out(db: Session, event: Event) -> bool:
    """Counts both kinds of place: the organizer may have changed the way to sell in between."""
    if event.member_limit <= 0:
        return False
    taken = sum(
        db.scalar(
            select(func.count())
            .select_from(model)
            .where(model.event_id == event.id, model.status.in_(active))
        )
        for model, active in ((Order, ACTIVE_ORDER), (Reservation, ACTIVE_RESERVATION))
    )
    return taken >= event.member_limit


def seller_name(db: Session, event: Event) -> str:
    if event.ticket_mode == TicketMode.fbx and event.business_id:
        business = db.get(Business, event.business_id)
        return business.title if business else ""
    owner = db.get(User, event.owner_id)
    return (owner.display_name if owner else None) or ""


def _error(field: str, message: str) -> EventInputError:
    return EventInputError([RowError(row=None, field=field, message=message)])
