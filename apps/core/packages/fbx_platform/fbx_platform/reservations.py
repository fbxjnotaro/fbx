"""Places that fbx takes no money for. The organizer says when one is paid: fbx cannot see it."""

from __future__ import annotations

import uuid
from typing import Any

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from fbx_platform.event_expiry import event_has_ended
from fbx_platform.locales import is_supported_locale
from fbx_platform.models import Event, Reservation, TicketMode, User, UserRole, UserStatus
from fbx_platform.ticket_mail import send_reservation_mail
from fbx_platform.ticket_sales import ACTIVE_RESERVATION, RESERVABLE, is_open, sold_out, twint_pay_url

def active_reservation(db: Session, event_id: uuid.UUID, user_id: str) -> Reservation | None:
    return db.scalar(
        select(Reservation).where(
            Reservation.event_id == event_id,
            Reservation.user_id == user_id,
            Reservation.status.in_(ACTIVE_RESERVATION),
        )
    )


def shown(event: Event, reservation: Reservation) -> dict[str, Any]:
    pay_url = None
    if (
        reservation.mode == TicketMode.twint
        and event.ticket_mode == TicketMode.twint
        and reservation.status == "reserved"
        and event.ticket_url
        and reservation.amount_cents
    ):
        pay_url = twint_pay_url(event.ticket_url, reservation.amount_cents, reservation.code)
    return {
        "id": str(reservation.id),
        "code": reservation.code,
        "mode": reservation.mode.value,
        "status": reservation.status,
        "amount_cents": reservation.amount_cents,
        "currency": reservation.currency,
        "pay_url": pay_url,
    }


def reserve(
    db: Session, user: User, event_id: uuid.UUID, amount_cents: int | None, locale: str
) -> dict[str, Any]:
    if not is_supported_locale(locale):
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, detail="invalid_locale")
    # Locked, so that two people cannot take the last place.
    event = db.get(Event, event_id, with_for_update=True, populate_existing=True)
    if event is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Event not found")
    existing = active_reservation(db, event.id, user.id)
    if existing is not None:
        return shown(event, existing)
    if event.ticket_mode not in RESERVABLE or not is_open(db, event):
        raise HTTPException(status.HTTP_409_CONFLICT, detail="not_on_sale")
    if event.owner_id == user.id:
        raise HTTPException(status.HTTP_409_CONFLICT, detail="own_event")
    buyer = db.get(User, user.id, with_for_update={"key_share": True}, populate_existing=True)
    if buyer is None or buyer.status != UserStatus.active:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, detail="not_authenticated")
    if amount_cents != event.price_cents:
        raise HTTPException(status.HTTP_409_CONFLICT, detail="price_changed")
    if sold_out(db, event):
        raise HTTPException(status.HTTP_409_CONFLICT, detail="sold_out")
    reservation = Reservation(
        event_id=event.id,
        user_id=user.id,
        mode=event.ticket_mode,
        status="reserved",
        amount_cents=event.price_cents,
        currency=event.currency,
        locale=locale,
    )
    db.add(reservation)
    db.commit()
    send_reservation_mail(db, reservation, "reserved")
    return shown(event, reservation)


def confirm_paid(db: Session, user: User, reservation_id: uuid.UUID) -> Reservation:
    reservation, event = _locked(db, reservation_id)
    if not _manages(event, user):
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="not_found")
    if reservation.status == "canceled":
        raise HTTPException(status.HTTP_409_CONFLICT, detail="canceled")
    if reservation.status == "reserved":
        reservation.status = "paid"
        db.commit()
        send_reservation_mail(db, reservation, "paid")
    return reservation


def cancel(db: Session, user: User, reservation_id: uuid.UUID) -> Reservation:
    """The visitor gives up an unpaid place. The organizer can take any back, and the visitor is told."""
    reservation, event = _locked(db, reservation_id)
    organizer = _manages(event, user)
    if not organizer and reservation.user_id != user.id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="not_found")
    if reservation.status == "canceled":
        return reservation
    if not organizer and reservation.status == "paid":
        raise HTTPException(status.HTTP_409_CONFLICT, detail="already_paid")
    reservation.status = "canceled"
    db.commit()
    if organizer:
        send_reservation_mail(db, reservation, "canceled")
    return reservation


def has_active(db: Session, event_id: uuid.UUID) -> bool:
    found = select(Reservation.id).where(
        Reservation.event_id == event_id, Reservation.status.in_(ACTIVE_RESERVATION)
    )
    return db.scalar(found.limit(1)) is not None


def people_wait_for(db: Session, owner_id: str) -> bool:
    """Whether others hold a place at an event of this account that is still to come."""
    held = select(Reservation.id).where(
        Reservation.event_id == Event.id, Reservation.status.in_(ACTIVE_RESERVATION)
    )
    events = db.scalars(select(Event).where(Event.owner_id == owner_id, held.exists()))
    return any(not event_has_ended(event) for event in events)


def _locked(db: Session, reservation_id: uuid.UUID) -> tuple[Reservation, Event]:
    reservation = db.get(Reservation, reservation_id, with_for_update=True, populate_existing=True)
    if reservation is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="not_found")
    return reservation, db.get(Event, reservation.event_id)


def _manages(event: Event, user: User) -> bool:
    return event.owner_id == user.id or user.role == UserRole.admin
