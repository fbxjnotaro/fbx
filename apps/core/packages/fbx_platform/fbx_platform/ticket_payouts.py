"""Pays sellers out three days after the event. Until then their share stays at Stripe.

A sale is a destination charge: the seller's share is in the seller's Stripe balance at once, and
that balance pays out only when fbx says so. Stripe holds it for 90 days at most.
"""

from __future__ import annotations

import logging
import uuid
from datetime import datetime, timedelta
from itertools import groupby

import stripe
from sqlalchemy import and_, or_, select
from sqlalchemy.orm import Session
from stripe import StripeClient

from fbx_platform.connect_sellers import ticket_client
from fbx_platform.event_expiry import as_utc, utc_now
from fbx_platform.models import ConnectSeller, Event, EventStatus, Order, TicketPayout
from fbx_platform.ticket_sales import tickets_ready

logger = logging.getLogger(__name__)

PAY_AFTER = timedelta(days=3)
STRIPE_HOLDS = timedelta(days=90)
_OPEN = ("pending", "in_transit")


def payout_day(event: Event, order: Order | None = None) -> datetime:
    ends = as_utc(event.ends_at)
    if order is not None:
        ends = max(ends, as_utc(order.event_ends_at))
    return ends + PAY_AFTER


def release_payouts(db: Session, now: datetime | None = None) -> int:
    """Returns how many payouts Stripe accepted."""
    if not tickets_ready():
        return 0
    client = ticket_client()
    _collect(db, client, as_utc(now or utc_now()))
    sent = 0
    waiting = db.scalars(select(TicketPayout.id).where(TicketPayout.stripe_payout_id.is_(None))).all()
    for payout_id in waiting:
        try:
            sent += _send(db, client, payout_id)
        except Exception:
            db.rollback()
            logger.exception("Could not send ticket payout %s", payout_id)
    _follow(db, client)
    return sent


def _collect(db: Session, client: StripeClient, now: datetime) -> None:
    """Group the orders whose money is due, one payout per event."""
    due = now - PAY_AFTER
    rows = db.execute(
        select(Order.event_id, Order.business_id, Order.id)
        .join(Event, Event.id == Order.event_id)
        .where(
            Order.status == "paid",
            Order.payout_id.is_(None),
            Order.paid_at > now - STRIPE_HOLDS,
            Order.event_ends_at <= due,
            Event.ends_at <= due,
            # An event its owner took down may never have happened. fbx settles that by hand.
            or_(
                Event.status == EventStatus.published,
                and_(Event.status == EventStatus.archived, Event.expired_at.isnot(None)),
            ),
        )
        .order_by(Order.event_id, Order.business_id)
    ).all()
    for (event_id, business_id), group in groupby(rows, key=lambda row: (row[0], row[1])):
        try:
            _collect_one(db, client, business_id, [row[2] for row in group])
        except Exception:
            db.rollback()
            logger.exception("Could not prepare the ticket payout of event %s", event_id)


def _collect_one(
    db: Session, client: StripeClient, business_id: uuid.UUID, order_ids: list[uuid.UUID]
) -> None:
    payable: list[Order] = []
    for order_id in order_ids:
        order = db.get(
            Order, order_id, with_for_update={"skip_locked": True}, populate_existing=True
        )
        if order is None or order.status != "paid" or order.payout_id is not None:
            continue
        # Asked at Stripe, so a refund or a dispute counts even when no webhook told fbx.
        intent = client.v1.payment_intents.retrieve(
            order.stripe_payment_intent_id, {"expand": ["latest_charge"]}
        )
        charge = intent.latest_charge
        if charge.refunded:
            order.status = "refunded"
        elif charge.disputed or charge.amount_refunded:
            logger.warning("Order %s is disputed or partly refunded, so its money is held", order.id)
        else:
            payable.append(order)
    share = sum(order.amount_cents - order.commission_cents for order in payable)
    if share > 0:
        payout = TicketPayout(business_id=business_id, amount_cents=share, status="waiting", attempts=0)
        db.add(payout)
        db.flush()
        for order in payable:
            order.payout_id = payout.id
    db.commit()


def _send(db: Session, client: StripeClient, payout_id: uuid.UUID) -> bool:
    payout = db.get(
        TicketPayout, payout_id, with_for_update={"skip_locked": True}, populate_existing=True
    )
    if payout is None or payout.stripe_payout_id is not None:
        db.commit()
        return False
    account = {"stripe_account": db.get(ConnectSeller, payout.business_id).stripe_account_id}
    balance = client.v1.balance.retrieve(None, account)
    available = sum(part.amount for part in balance.available if part.currency == "chf")
    if available < payout.amount_cents:
        # A late sale: Stripe releases card money some days after the payment.
        db.commit()
        return False
    try:
        sent = client.v1.payouts.create(
            {
                "amount": payout.amount_cents,
                "currency": "chf",
                "metadata": {"fbx_ticket_payout": str(payout.id)},
            },
            {**account, "idempotency_key": f"fbx-ticket-payout-{payout.id}-{payout.attempts}"},
        )
    except stripe.InvalidRequestError:
        # Refused for sure, for example without a bank account. Nothing was paid.
        payout.attempts += 1
        db.commit()
        logger.exception("Stripe refused ticket payout %s", payout.id)
        return False
    payout.stripe_payout_id = sent.id
    payout.status = sent.status
    db.commit()
    return True


def _follow(db: Session, client: StripeClient) -> None:
    """A bank can still send the money back. Then somebody has to look at it."""
    for payout in db.scalars(select(TicketPayout).where(TicketPayout.status.in_(_OPEN))).all():
        account = db.get(ConnectSeller, payout.business_id).stripe_account_id
        try:
            now = client.v1.payouts.retrieve(payout.stripe_payout_id, None, {"stripe_account": account})
        except stripe.StripeError:
            logger.exception("Could not read ticket payout %s", payout.id)
            continue
        if now.status in ("failed", "canceled"):
            logger.error("Ticket payout %s %s at Stripe", payout.id, now.status)
        payout.status = now.status
    db.commit()
