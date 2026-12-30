"""What the organizer sees about one event: who has a place, and who gets which money."""

from __future__ import annotations

from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from fbx_platform.models import Event, Order, Reservation, TicketPayout, User
from fbx_platform.ticket_payouts import payout_day


def overview(db: Session, event: Event) -> dict[str, Any]:
    orders = db.execute(
        select(Order, User.display_name, TicketPayout.status)
        .join(User, User.id == Order.buyer_id)
        .outerjoin(TicketPayout, TicketPayout.id == Order.payout_id)
        .where(Order.event_id == event.id, Order.status.in_(("paid", "refunded")))
        .order_by(Order.paid_at)
    ).all()
    reservations = db.execute(
        select(Reservation, User.display_name)
        .join(User, User.id == Reservation.user_id)
        .where(Reservation.event_id == event.id)
        .order_by(Reservation.created_at)
    ).all()
    kept = [order for order, _, _ in orders if order.status == "paid"]
    paid = sum(order.amount_cents for order in kept)
    commission = sum(order.commission_cents for order in kept)
    return {
        "event": {
            "id": str(event.id),
            "name": event.name,
            "mode": event.ticket_mode.value if event.ticket_mode else None,
        },
        "places": event.member_limit,
        "sales": {
            "count": len(kept),
            "visitors_cents": paid,
            "commission_cents": commission,
            "seller_cents": paid - commission,
            "currency": "CHF",
            "payout_from": max(payout_day(event, order) for order in kept).isoformat()
            if kept
            else None,
        },
        "orders": [
            {
                "id": str(order.id),
                "name": name,
                "status": order.status,
                "amount_cents": order.amount_cents,
                "commission_cents": order.commission_cents,
                "seller_cents": order.amount_cents - order.commission_cents,
                "paid_at": order.paid_at.isoformat() if order.paid_at else None,
                "payout": payout,
            }
            for order, name, payout in orders
        ],
        "reservations": [
            {
                "id": str(reservation.id),
                "code": reservation.code,
                "name": name,
                "mode": reservation.mode.value,
                "status": reservation.status,
                "amount_cents": reservation.amount_cents,
                "currency": reservation.currency,
            }
            for reservation, name in reservations
        ],
    }
