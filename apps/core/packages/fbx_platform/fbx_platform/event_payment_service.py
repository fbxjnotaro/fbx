"""Event ticket quote, checkout, and payment confirmation."""

from __future__ import annotations

import uuid

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from fbx_platform.config import get_settings
from fbx_platform.event_rsvp_service import confirm_event_attendance
from fbx_platform.fee_service import get_platform_fee_percent, quote_event_ticket
from fbx_platform.firestore_events import FirestoreEvent, get_firestore_event
from fbx_platform.models import (
    Business,
    EventFeeDisplayMode,
    EventPayment,
    EventPaymentStatus,
    User,
    UserRole,
)
from fbx_platform.stripe_service import create_checkout_session, ensure_customer
from fbx_platform.subscription_service import assert_connect_ready


class EventPaymentError(HTTPException):
    def __init__(self, detail: str, code: int = status.HTTP_422_UNPROCESSABLE_ENTITY) -> None:
        super().__init__(status_code=code, detail=detail)


def _load_event_or_404(event_id: str) -> FirestoreEvent:
    event = get_firestore_event(event_id)
    if event is None:
        raise EventPaymentError("Event not found", status.HTTP_404_NOT_FOUND)
    return event


def _validate_event_for_purchase(event: FirestoreEvent, buyer: User) -> None:
    if not event.is_paid:
        raise EventPaymentError("Event is free — RSVP without payment")
    if not event.is_public:
        raise EventPaymentError("Event is not public")
    if event.is_past():
        raise EventPaymentError("Event has already started or ended")
    if event.is_full():
        raise EventPaymentError("Event is full")
    if event.owner_id == buyer.id:
        raise EventPaymentError("Cannot purchase your own event")
    if buyer.id in event.confirm_members:
        raise EventPaymentError("Already joined this event")


def resolve_business_for_event(
    db: Session,
    *,
    event: FirestoreEvent,
    business_id: uuid.UUID | None = None,
) -> Business:
    owner = db.get(User, event.owner_id)
    if owner is None:
        raise EventPaymentError("Event owner not found", status.HTTP_404_NOT_FOUND)
    if owner.role != UserRole.partner:
        raise EventPaymentError("Paid events require a Partner account")

    if business_id is not None:
        business = db.get(Business, business_id)
        if business is None or business.owner_id != event.owner_id:
            raise EventPaymentError("Business not found", status.HTTP_404_NOT_FOUND)
        assert_connect_ready(business)
        return business

    if event.business_id:
        try:
            bid = uuid.UUID(event.business_id)
        except ValueError as exc:
            raise EventPaymentError("Invalid business on event") from exc
        business = db.get(Business, bid)
        if business is None or business.owner_id != event.owner_id:
            raise EventPaymentError("Business on event not found", status.HTTP_404_NOT_FOUND)
        assert_connect_ready(business)
        return business

    stmt = select(Business).where(
        Business.owner_id == event.owner_id,
        Business.connect_onboarding_complete.is_(True),
        Business.stripe_connect_account_id.isnot(None),
    )
    businesses = list(db.scalars(stmt).all())
    if len(businesses) == 1:
        return businesses[0]
    if len(businesses) == 0:
        raise EventPaymentError("Connect onboarding required before selling paid events")
    raise EventPaymentError("Multiple businesses — set businessId on the event")


def quote_sample_ticket(
    db: Session,
    *,
    owner: User,
    business_id: uuid.UUID,
    sample_list_price_cents: int,
):
    business = db.get(Business, business_id)
    if business is None or business.owner_id != owner.id:
        raise EventPaymentError("Business not found", status.HTTP_404_NOT_FOUND)
    fee_percent = get_platform_fee_percent(owner.role)
    quote = quote_event_ticket(
        list_price_cents=sample_list_price_cents,
        fee_percent=fee_percent,
        display_mode=business.event_fee_display_mode,
    )
    return quote, business


def build_event_quote(
    db: Session,
    *,
    event_id: str,
    buyer: User,
    business_id: uuid.UUID | None = None,
):
    event = _load_event_or_404(event_id)
    _validate_event_for_purchase(event, buyer)
    business = resolve_business_for_event(db, event=event, business_id=business_id)
    owner = db.get(User, event.owner_id)
    fee_percent = get_platform_fee_percent(owner.role if owner else UserRole.partner)
    quote = quote_event_ticket(
        list_price_cents=event.list_price_cents,
        fee_percent=fee_percent,
        display_mode=business.event_fee_display_mode,
    )
    return quote, business, event


def create_event_checkout_session(
    db: Session,
    *,
    event_id: str,
    buyer: User,
    business_id: uuid.UUID | None = None,
) -> dict:
    event = _load_event_or_404(event_id)
    _validate_event_for_purchase(event, buyer)
    business = resolve_business_for_event(db, event=event, business_id=business_id)
    owner = db.get(User, event.owner_id)
    fee_percent = get_platform_fee_percent(owner.role if owner else UserRole.partner)
    quote = quote_event_ticket(
        list_price_cents=event.list_price_cents,
        fee_percent=fee_percent,
        display_mode=business.event_fee_display_mode,
    )

    settings = get_settings()
    customer_id = ensure_customer(buyer.stripe_customer_id, buyer.email, buyer.id)
    if buyer.stripe_customer_id != customer_id:
        buyer.stripe_customer_id = customer_id
        db.commit()

    session = create_checkout_session(
        customer_id=customer_id,
        price_id=None,
        amount_cents=quote.customer_total_cents,
        mode="payment",
        return_url=settings.stripe_event_checkout_return_url,
        metadata={
            "fbx_checkout_kind": "event_ticket",
            "fbx_event_id": event_id,
            "fbx_business_id": str(business.id),
            "fbx_owner_id": event.owner_id,
            "fbx_user_id": buyer.id,
            "product_name": event.name,
            "list_price_cents": str(quote.list_price_cents),
            "fee_cents": str(quote.fee_cents),
        },
        connect_account_id=business.stripe_connect_account_id,
        application_fee_cents=quote.fee_cents,
    )
    return {
        "session_id": session["id"],
        "client_secret": session["client_secret"],
        "checkout_url": session.get("url"),
        "quote": quote,
    }


def apply_event_ticket_payment(
    db: Session,
    *,
    session: dict,
    expected_buyer_id: str | None = None,
) -> EventPayment | None:
    metadata = session.get("metadata") or {}
    if metadata.get("fbx_checkout_kind") != "event_ticket":
        return None

    event_id = metadata.get("fbx_event_id")
    business_id_raw = metadata.get("fbx_business_id")
    owner_id = metadata.get("fbx_owner_id")
    buyer_id = metadata.get("fbx_user_id") or expected_buyer_id
    session_id = session.get("id")

    if not event_id or not business_id_raw or not buyer_id or not session_id:
        return None

    existing = db.scalar(
        select(EventPayment).where(EventPayment.stripe_session_id == str(session_id))
    )
    if existing is not None:
        return existing

    list_price_cents = int(metadata.get("list_price_cents") or 0)
    fee_cents = int(metadata.get("fee_cents") or 0)
    customer_total_cents = int(session.get("amount_total") or list_price_cents + fee_cents)

    payment = EventPayment(
        event_id=str(event_id),
        business_id=uuid.UUID(str(business_id_raw)),
        buyer_id=str(buyer_id),
        owner_id=str(owner_id or ""),
        list_price_cents=list_price_cents,
        fee_cents=fee_cents,
        customer_total_cents=customer_total_cents,
        stripe_session_id=str(session_id),
        status=EventPaymentStatus.paid.value,
    )
    db.add(payment)
    db.commit()
    db.refresh(payment)

    confirm_event_attendance(event_id=str(event_id), buyer_id=str(buyer_id))
    return payment
