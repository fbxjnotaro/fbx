"""Buy one ticket: a pending order, a Stripe invoice, then paid through the webhook."""

from __future__ import annotations

import logging
import urllib.request
import uuid
from datetime import datetime, timedelta
from typing import Any
from zoneinfo import ZoneInfo

from fastapi import HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session
from stripe import StripeClient

from fbx_platform.config import get_settings
from fbx_platform.connect_sellers import ticket_client
from fbx_platform.event_expiry import as_utc, event_end_at, utc_now
from fbx_platform.event_input import EventInputError, RowError
from fbx_platform.locales import is_supported_locale
from fbx_platform.mailer import one_line, send_email, web
from fbx_platform.models import (
    Business,
    ConnectSeller,
    Event,
    EventStatus,
    Order,
    Reservation,
    TicketMode,
    User,
    UserStatus,
)
from fbx_platform.reservations import active_reservation, has_active, shown
from fbx_platform.ticket_sales import (
    ACTIVE_ORDER,
    ACTIVE_RESERVATION,
    is_open,
    prices,
    seller_name,
    sold_out,
    tickets_ready,
    visitor_price_cents,
)

logger = logging.getLogger(__name__)

HOLD = timedelta(minutes=30)
SALE_WINDOW = timedelta(days=80)

_ITEM = {
    "en": "Ticket: {name}, {date}",
    "de": "Ticket: {name}, {date}",
    "fr": "Billet : {name}, {date}",
    "it": "Biglietto: {name}, {date}",
    "es": "Entrada: {name}, {date}",
}
_MAIL = {
    "en": (
        "Functional Box: your ticket for {event}",
        "{event}\n{when}\n{place}Amount: {amount}\nSold by {seller}\n\nOrder and invoice: {link}",
    ),
    "de": (
        "Functional Box: dein Ticket für {event}",
        "{event}\n{when}\n{place}Betrag: {amount}\nVerkauft von {seller}\n\nBestellung und Rechnung: {link}",
    ),
    "fr": (
        "Functional Box : votre billet pour {event}",
        "{event}\n{when}\n{place}Montant : {amount}\nVendu par {seller}\n\nCommande et facture : {link}",
    ),
    "it": (
        "Functional Box: il tuo biglietto per {event}",
        "{event}\n{when}\n{place}Importo: {amount}\nVenduto da {seller}\n\nOrdine e fattura: {link}",
    ),
    "es": (
        "Functional Box: tu entrada para {event}",
        "{event}\n{when}\n{place}Importe: {amount}\nVendido por {seller}\n\nPedido y factura: {link}",
    ),
}


def offer(db: Session, event: Event | None) -> dict[str, Any] | None:
    """What one ticket by card costs and who sells it, or None when it is not on sale."""
    if (
        event is None
        or event.ticket_mode != TicketMode.fbx
        or not is_open(db, event)
        or event_end_at(event) > utc_now() + SALE_WINDOW
    ):
        return None
    business = db.get(Business, event.business_id)
    seller = db.get(ConnectSeller, event.business_id)
    if seller.card_payments_status != "active" or seller.transfers_status != "active":
        return None
    split = prices(event)
    return {
        "price_cents": split.visitor_cents,
        "commission_cents": split.commission_cents,
        "currency": event.currency,
        "seller_name": business.title,
        "vat_rate_bps": business.vat_rate_bps,
        "legal_name": business.legal_name,
        "street": business.street,
        "postal_code": business.postal_code,
        "city": business.city,
        "uid": business.uid,
    }


def search_ticket(db: Session, event: Event) -> dict[str, Any] | None:
    """The button on the map and on the event page."""
    if event.ticket_mode is None or not tickets_ready():
        return None
    if not (offer(db, event) if event.ticket_mode == TicketMode.fbx else is_open(db, event)):
        return None
    return {
        "event_id": str(event.id),
        "mode": event.ticket_mode.value,
        "seller_name": seller_name(db, event),
        "url": event.ticket_url if event.ticket_mode == TicketMode.external else None,
    }


def ticket_page(db: Session, user: User, event_id: uuid.UUID) -> dict[str, Any]:
    event = db.get(Event, event_id)
    if event is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Event not found")
    active = _active_order(db, event.id, user.id)
    reservation = active_reservation(db, event.id, user.id)
    visible = event.owner_id == user.id or user.role.value == "admin" or (
        event.is_public and event.status == EventStatus.published
    )
    if not visible and active is None and reservation is None:
        raise HTTPException(status.HTTP_403_FORBIDDEN, detail="Not allowed")
    by_card = event.ticket_mode == TicketMode.fbx
    on_sale = offer(db, event) is not None if by_card else is_open(db, event)
    unavailable = None
    if event.owner_id == user.id:
        unavailable = "own_event"
    elif not on_sale:
        unavailable = "not_on_sale"
    elif sold_out(db, event):
        unavailable = "sold_out"
    business = db.get(Business, event.business_id) if by_card and event.business_id else None
    seller = db.get(ConnectSeller, event.business_id) if business else None
    return {
        "event": _event_bits(event),
        "mode": event.ticket_mode.value if event.ticket_mode else None,
        "price_cents": visitor_price_cents(event),
        "currency": event.currency,
        "seller_name": seller_name(db, event),
        "vat_rate_bps": business.vat_rate_bps if business else None,
        "unavailable": unavailable,
        "publishable_key": get_settings().stripe_publishable_key,
        "seller_account_id": seller.stripe_account_id if seller else None,
        "order": {"id": str(active.id), "status": active.status} if active else None,
        "reservation": shown(event, reservation) if reservation else None,
    }


def start_order(
    db: Session, client: StripeClient, user: User, event_id: uuid.UUID, amount_cents: int, locale: str
) -> dict[str, str]:
    if not is_supported_locale(locale) or locale not in _MAIL:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, detail="invalid_locale")
    return _start(db, client, user, event_id, amount_cents, locale, retried=False)


def read_order(db: Session, user: User, order_id: uuid.UUID) -> dict[str, Any]:
    order = db.get(Order, order_id)
    if order is None or order.buyer_id != user.id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="not_found")
    event = db.get(Event, order.event_id)
    return {
        "id": str(order.id),
        "status": order.status,
        "amount_cents": order.amount_cents,
        "currency": order.currency,
        "vat_cents": order.vat_cents,
        "vat_rate_bps": order.seller_vat_rate_bps,
        "seller_name": order.seller_name,
        "invoice_number": order.invoice_number,
        "paid_at": order.paid_at.isoformat() if order.paid_at else None,
        "event": _event_bits(event) if event else None,
    }


def invoice_pdf(db: Session, user: User, order_id: uuid.UUID) -> bytes:
    order = db.get(Order, order_id)
    if order is None or order.buyer_id != user.id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="not_found")
    if order.status != "paid" or not order.stripe_invoice_id:
        raise HTTPException(status.HTTP_409_CONFLICT, detail="order_not_paid")
    try:
        invoice = ticket_client().v1.invoices.retrieve(order.stripe_invoice_id)
        url = invoice.invoice_pdf
        if not url:
            raise HTTPException(status.HTTP_502_BAD_GATEWAY, detail="invoice_unavailable")
        request = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(request, timeout=30) as response:
            return response.read()
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(status.HTTP_502_BAD_GATEWAY, detail="invoice_unavailable") from None


def handle_invoice_paid(db: Session, data: dict[str, Any]) -> None:
    metadata = data.get("metadata") or {}
    if metadata.get("fbx_checkout_kind") != "ticket":
        return
    order_id = metadata.get("fbx_order_id")
    try:
        oid = uuid.UUID(str(order_id))
    except (ValueError, TypeError):
        logger.error("ticket invoice.paid without a valid order id")
        return
    order = db.get(Order, oid, with_for_update=True, populate_existing=True)
    if order is None:
        logger.error("ticket invoice.paid for unknown order %s", order_id)
        return
    if order.status == "canceled":
        logger.error("paid invoice %s for canceled order %s", data.get("id"), order.id)
        return
    if order.status == "pending":
        invoice = ticket_client().v1.invoices.retrieve(order.stripe_invoice_id)
        if invoice.status != "paid":
            return
        if (
            invoice.id != order.stripe_invoice_id
            or invoice.amount_paid != order.amount_cents
            or invoice.currency != "chf"
        ):
            raise RuntimeError("paid invoice does not match the order")
        payments = ticket_client().v1.invoice_payments.list(
            {"invoice": invoice.id, "status": "paid"}
        )
        payment_intent = payments.data[0].payment.payment_intent
        if hasattr(payment_intent, "id"):
            payment_intent = payment_intent.id
        order.status = "paid"
        order.paid_at = utc_now()
        order.stripe_payment_intent_id = str(payment_intent)
        db.commit()
    order = db.get(Order, oid, with_for_update=True, populate_existing=True)
    if order is None or order.status != "paid" or order.confirmation_sent_at is not None:
        return
    buyer = db.get(User, order.buyer_id)
    event = db.get(Event, order.event_id)
    if buyer is None or not buyer.email or event is None:
        return
    _send_confirmation(order, buyer, event)
    order.confirmation_sent_at = utc_now()
    db.commit()


def cancel_expired_orders(db: Session) -> int:
    now = utc_now()
    pending = db.scalars(
        select(Order.id).where(Order.status == "pending", Order.expires_at <= now)
    ).all()
    if not pending:
        return 0
    client = ticket_client()
    canceled = 0
    for order_id in pending:
        try:
            order = db.get(
                Order, order_id, with_for_update={"skip_locked": True}, populate_existing=True
            )
            if order is None or order.status != "pending" or as_utc(order.expires_at) > utc_now():
                db.commit()
                continue
            if _cancel_locked(db, client, order) == "canceled":
                canceled += 1
            db.commit()
        except Exception:
            db.rollback()
            logger.exception("Could not cancel expired order %s", order_id)
    return canceled


def upcoming_tickets(db: Session, buyer_id: str) -> int:
    def count(model: type, person, statuses: tuple[str, ...]) -> int:
        held = select(func.count()).select_from(model).join(Event, Event.id == model.event_id)
        return db.scalar(
            held.where(person == buyer_id, model.status.in_(statuses), Event.ends_at > utc_now())
        )

    return count(Order, Order.buyer_id, ("paid",)) + count(
        Reservation, Reservation.user_id, ACTIVE_RESERVATION
    )


def end_orders(db: Session, buyer_id: str) -> None:
    """Before an account is deleted: void unpaid invoices and delete the buyer's customers at Stripe.

    The customers carry the buyer's name. Stripe keeps the invoices. Any doubt raises, so the
    account stays. Safe to repeat.
    """
    orders = db.scalars(
        select(Order)
        .where(Order.buyer_id == buyer_id)
        .with_for_update()
        .execution_options(populate_existing=True)
    ).all()
    client = ticket_client() if any(order.stripe_invoice_id for order in orders) else None
    for order in orders:
        if order.status == "pending":
            _cancel_locked(db, client, order)
        if order.stripe_invoice_id:
            customer_id = client.v1.invoices.retrieve(order.stripe_invoice_id).customer
            if not getattr(client.v1.customers.retrieve(customer_id), "deleted", False):
                client.v1.customers.delete(customer_id)
    db.flush()


def event_has_orders(db: Session, event_id: uuid.UUID) -> bool:
    """Whether somebody bought or holds a place, so the event may not just disappear."""
    order = select(Order.id).where(Order.event_id == event_id).limit(1)
    return db.scalar(order) is not None or has_active(db, event_id)


def events_with_places(db: Session, owner_id: str) -> set[uuid.UUID]:
    bought = select(Order.event_id).join(Event, Event.id == Order.event_id)
    held = select(Reservation.event_id).join(Event, Event.id == Reservation.event_id)
    return {
        *db.scalars(bought.where(Event.owner_id == owner_id, Order.status.in_(("paid", "refunded")))),
        *db.scalars(held.where(Event.owner_id == owner_id)),
    }


def check_new_end(db: Session, event: Event) -> None:
    """Stripe holds the money 90 days at most, so a sold event cannot move beyond that."""
    first = db.scalar(
        select(func.min(Order.paid_at)).where(
            Order.event_id == event.id, Order.status == "paid", Order.payout_id.is_(None)
        )
    )
    if first is not None and event_end_at(event) > as_utc(first) + SALE_WINDOW:
        message = "Tickets are already sold: the event must end within 80 days of the first sale"
        raise EventInputError([RowError(row=None, field="to_datetime", message=message)])


def _start(
    db: Session,
    client: StripeClient,
    user: User,
    event_id: uuid.UUID,
    amount_cents: int,
    locale: str,
    retried: bool,
) -> dict[str, str]:
    order = _reserve(db, user, event_id, amount_cents, locale)
    order = db.get(Order, order.id, with_for_update=True, populate_existing=True)
    if order is None:
        raise HTTPException(status.HTTP_409_CONFLICT, detail="not_on_sale")
    if order.status == "paid":
        raise HTTPException(status.HTTP_409_CONFLICT, detail="already_bought")
    if order.status != "pending":
        db.commit()
        if retried:
            raise HTTPException(status.HTTP_409_CONFLICT, detail="not_on_sale")
        return _start(db, client, user, event_id, amount_cents, locale, retried=True)
    if order.stripe_invoice_id:
        invoice = client.v1.invoices.retrieve(
            order.stripe_invoice_id, {"expand": ["confirmation_secret"]}
        )
        if invoice.status == "paid":
            raise HTTPException(status.HTTP_409_CONFLICT, detail="payment_processing")
        event = db.get(Event, order.event_id)
        sold = offer(db, event)
        same = (
            invoice.status == "open"
            and sold is not None
            and order.amount_cents == sold["price_cents"]
            and order.commission_cents == sold["commission_cents"]
            and all(
                getattr(order, key) == value
                for key, value in _seller_copy(event, sold).items()
            )
        )
        if same:
            secret = invoice.confirmation_secret.client_secret
            db.commit()
            return {"order_id": str(order.id), "client_secret": secret}
        outcome = _cancel_locked(db, client, order)
        db.commit()
        if outcome == "paid":
            raise HTTPException(status.HTTP_409_CONFLICT, detail="payment_processing")
        if retried:
            raise HTTPException(status.HTTP_409_CONFLICT, detail="not_on_sale")
        return _start(db, client, user, event_id, amount_cents, locale, retried=True)
    try:
        secret = _create_invoice(db, client, order, user)
    except Exception:
        order.status = "canceled"
        db.commit()
        raise
    db.commit()
    return {"order_id": str(order.id), "client_secret": secret}


def _reserve(
    db: Session, user: User, event_id: uuid.UUID, amount_cents: int, locale: str
) -> Order:
    event = db.get(Event, event_id, with_for_update=True, populate_existing=True)
    if event is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Event not found")
    active = _active_order(db, event.id, user.id)
    if active is not None and active.status == "paid":
        raise HTTPException(status.HTTP_409_CONFLICT, detail="already_bought")
    sold = offer(db, event)
    if sold is None:
        raise HTTPException(status.HTTP_409_CONFLICT, detail="not_on_sale")
    if event.owner_id == user.id:
        raise HTTPException(status.HTTP_409_CONFLICT, detail="own_event")
    # Another tab can close the account while this one waits. Then nothing may be sold to it.
    buyer = db.get(User, user.id, with_for_update={"key_share": True}, populate_existing=True)
    if buyer is None or buyer.status != UserStatus.active:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, detail="not_authenticated")
    if amount_cents != sold["price_cents"]:
        raise HTTPException(status.HTTP_409_CONFLICT, detail="price_changed")
    if active is not None:
        active.expires_at = utc_now() + HOLD
        active.locale = locale
        db.commit()
        return active
    if sold_out(db, event):
        raise HTTPException(status.HTTP_409_CONFLICT, detail="sold_out")
    order = Order(
        event_id=event.id,
        buyer_id=user.id,
        status="pending",
        amount_cents=sold["price_cents"],
        commission_cents=sold["commission_cents"],
        currency="CHF",
        locale=locale,
        expires_at=utc_now() + HOLD,
        event_ends_at=event.ends_at,
        **_seller_copy(event, sold),
    )
    db.add(order)
    db.commit()
    db.refresh(order)
    return order


def _create_invoice(db: Session, client: StripeClient, order: Order, user: User) -> str:
    event = db.get(Event, order.event_id)
    seller = db.get(ConnectSeller, order.business_id)
    if event is None or seller is None:
        raise HTTPException(status.HTTP_409_CONFLICT, detail="not_on_sale")
    tax_rates: list[str] = []
    rate = order.seller_vat_rate_bps or 0
    if rate > 0:
        tax_rates = [_tax_rate(client, rate)]
    customer = client.v1.customers.create(
        {
            "name": user.display_name or user.email,
            "preferred_locales": [order.locale],
            "metadata": {"fbx_order_id": str(order.id)},
        },
        {"idempotency_key": f"fbx-order-{order.id}-customer"},
    )
    footer = _footer(order)
    invoice_params: dict[str, Any] = {
        "customer": customer.id,
        "currency": "chf",
        "auto_advance": False,
        "collection_method": "charge_automatically",
        "on_behalf_of": seller.stripe_account_id,
        "transfer_data": {"destination": seller.stripe_account_id},
        "application_fee_amount": order.commission_cents,
        "issuer": {"type": "account", "account": seller.stripe_account_id},
        "payment_settings": {"payment_method_types": ["card"]},
        "rendering": {"pdf": {"page_size": "a4"}},
        "metadata": {"fbx_checkout_kind": "ticket", "fbx_order_id": str(order.id)},
    }
    if footer:
        invoice_params["footer"] = footer
    invoice = client.v1.invoices.create(
        invoice_params, {"idempotency_key": f"fbx-order-{order.id}-invoice"}
    )
    when = as_utc(event.starts_at).astimezone(ZoneInfo(event.timezone)).strftime("%Y-%m-%d")
    item: dict[str, Any] = {
        "customer": customer.id,
        "invoice": invoice.id,
        "amount": order.amount_cents,
        "currency": "chf",
        "description": _ITEM[order.locale].format(name=one_line(event.name), date=when),
    }
    if tax_rates:
        item["tax_rates"] = tax_rates
    client.v1.invoice_items.create(item, {"idempotency_key": f"fbx-order-{order.id}-item"})
    invoice = client.v1.invoices.finalize_invoice(
        invoice.id,
        {"auto_advance": False, "expand": ["confirmation_secret"]},
        {"idempotency_key": f"fbx-order-{order.id}-finalize"},
    )
    secret = getattr(getattr(invoice, "confirmation_secret", None), "client_secret", None)
    if invoice.total != order.amount_cents or invoice.currency != "chf" or not secret:
        raise HTTPException(status.HTTP_502_BAD_GATEWAY, detail="invoice_mismatch")
    taxes = invoice.total_taxes or []
    order.stripe_invoice_id = invoice.id
    order.invoice_number = invoice.number
    order.vat_cents = sum(getattr(tax, "amount", 0) or 0 for tax in taxes)
    return secret


def _tax_rate(client: StripeClient, bps: int) -> str:
    listed = client.v1.tax_rates.list({"active": True, "inclusive": True, "limit": 100})
    wanted = bps / 100
    for rate in listed.data:
        if rate.percentage == wanted and rate.country == "CH" and rate.display_name == "MWST":
            return rate.id
    created = client.v1.tax_rates.create(
        {
            "display_name": "MWST",
            "percentage": wanted,
            "inclusive": True,
            "country": "CH",
        },
        {"idempotency_key": f"fbx-ticket-vat-{bps}"},
    )
    return created.id


def _cancel_locked(db: Session, client: StripeClient, order: Order) -> str:
    if order.status != "pending":
        return order.status
    if order.stripe_invoice_id:
        invoice = client.v1.invoices.retrieve(order.stripe_invoice_id)
        if invoice.status == "paid":
            return "paid"
        if invoice.status == "open":
            client.v1.invoices.void_invoice(order.stripe_invoice_id)
        elif invoice.status != "void":
            return "pending"
    order.status = "canceled"
    return "canceled"


def _seller_copy(event: Event, sold: dict[str, Any]) -> dict[str, Any]:
    return {
        "business_id": event.business_id,
        "seller_name": sold["seller_name"],
        "seller_legal_name": sold["legal_name"],
        "seller_street": sold["street"],
        "seller_postal_code": sold["postal_code"],
        "seller_city": sold["city"],
        "seller_uid": sold["uid"],
        "seller_vat_rate_bps": sold["vat_rate_bps"],
    }


def _active_order(db: Session, event_id: uuid.UUID, buyer_id: str) -> Order | None:
    return db.scalar(
        select(Order).where(
            Order.event_id == event_id,
            Order.buyer_id == buyer_id,
            Order.status.in_(ACTIVE_ORDER),
        )
    )


def _event_bits(event: Event) -> dict[str, Any]:
    return {
        "id": str(event.id),
        "name": event.name,
        "starts_at": event.starts_at.isoformat(),
        "ends_at": event.ends_at.isoformat(),
        "timezone": event.timezone,
        "location": event.location,
    }


def _footer(order: Order) -> str | None:
    lines = [
        line
        for line in (
            order.seller_legal_name,
            order.seller_street,
            " ".join(part for part in (order.seller_postal_code, order.seller_city) if part),
            (order.seller_uid + (" MWST" if order.seller_vat_rate_bps is not None else ""))
            if order.seller_uid
            else None,
        )
        if line
    ]
    return "\n".join(lines) if lines else None


def _send_confirmation(order: Order, buyer: User, event: Event) -> None:
    locale = order.locale if order.locale in _MAIL else "en"
    subject, body = _MAIL[locale]
    starts = as_utc(event.starts_at).astimezone(ZoneInfo(event.timezone))
    when = starts.strftime("%Y-%m-%d %H:%M")
    place = f"{one_line(event.location)}\n" if event.location else ""
    send_email(
        buyer.email,
        subject.format(event=one_line(event.name)),
        body.format(
            event=one_line(event.name),
            when=when,
            place=place,
            amount=f"CHF {order.amount_cents / 100:.2f}",
            seller=one_line(order.seller_name),
            link=web(f"orders/{order.id}"),
        ),
    )
