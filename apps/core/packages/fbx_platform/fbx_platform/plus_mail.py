"""fbx Plus e-mails. All use the `send_email` design; Stripe has no address to write to."""

from __future__ import annotations

import logging
import re
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from sqlalchemy import select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from fbx_platform.config import get_settings
from fbx_platform.event_expiry import as_utc, utc_now
from fbx_platform.mailer import send_email
from fbx_platform.models import Event, PlusNotice, PlusSubscription, User, UserProfile
from fbx_platform.plus import in_zone, is_active, offers_on_map

logger = logging.getLogger(__name__)

_EVENTS_PER_EMAIL = 10
_LINK = re.compile(r"https?://\S+")


def send_payment_received(
    db: Session, user: User, subscription: PlusSubscription, invoice: dict
) -> None:
    number = f"\nInvoice: {invoice['number']}" if invoice.get("number") else ""
    # Stripe stops serving the link 30 to 60 days after the invoice is due.
    pdf = invoice.get("invoice_pdf")
    download = f"Download your invoice (PDF) within 30 days: {pdf}\n\n" if pdf else ""
    _send_once(
        db,
        [f"paid:{invoice['id']}"],
        user.email,
        "Functional Box: fbx Plus payment received",
        f"Thank you. We received your payment for fbx Plus.\n\n"
        f"Plan: {_plan(subscription)}\nPaid: {_amount(invoice, 'amount_paid')}{number}\n"
        f"Next renewal: {_day(subscription.current_period_end)}\n\n"
        f"{download}"
        f"See events with free food or drinks: {_web('explore')}\n"
        f"Manage or cancel your plan: {_web('plus')}",
    )


def send_payment_failed(
    db: Session, user: User, subscription: PlusSubscription, invoice: dict
) -> None:
    _send_once(
        db,
        [f"failed:{invoice['id']}"],
        user.email,
        "Functional Box: your fbx Plus renewal was not paid",
        f"Your card did not accept the renewal of fbx Plus ({_plan(subscription)}, "
        f"{_amount(invoice, 'amount_due')}).\n\n"
        "Until it is paid, your account works as a free account.\n\n"
        f"Update your card: {_web('plus')}",
    )


def send_cancelled(
    db: Session, user: User, subscription: PlusSubscription, canceled_at: int | None
) -> None:
    until = _day(subscription.current_period_end)
    _send_once(
        db,
        [f"cancelled:{subscription.stripe_subscription_id}:{canceled_at}"],
        user.email,
        "Functional Box: fbx Plus cancelled",
        f"Your fbx Plus plan will not renew. You keep access until {until}, "
        "then your account goes back to free.\n\n"
        f"Changed your mind? Keep your plan: {_web('plus')}",
    )


def send_new_offers(db: Session, now: datetime | None = None) -> int:
    """Tell each member about new events with free food or drink near their address."""
    now = now or utc_now()
    events = db.scalars(
        select(Event)
        .where(*offers_on_map(now), Event.plus_announced_at.is_(None))
        .order_by(Event.starts_at)
    ).all()
    if not events:
        return 0
    members = db.execute(
        select(User, UserProfile, PlusSubscription)
        .join(UserProfile, UserProfile.user_id == User.id)
        .join(PlusSubscription, PlusSubscription.user_id == User.id)
        .where(UserProfile.location_latitude.isnot(None), UserProfile.location_longitude.isnot(None))
    ).all()
    sent = failed = 0
    for user, profile, subscription in members:
        if not is_active(subscription, now):
            continue
        lat, lng = float(profile.location_latitude), float(profile.location_longitude)
        nearby = {
            f"new:{user.id}:{event.id}": event
            for event in events
            if event.owner_id != user.id and in_zone(event.latitude, event.longitude, lat, lng)
        }
        known = set(db.scalars(select(PlusNotice.key).where(PlusNotice.key.in_(list(nearby)))))
        fresh = {key: event for key, event in nearby.items() if key not in known}
        if not fresh:
            continue
        try:
            sent += _send_once(db, list(fresh), user.email, *_new_offers_email(list(fresh.values())))
        except Exception:
            failed += 1
            logger.exception("Could not send new fbx Plus offers to user %s", user.id)
    # After a failed send, the next passes try again for a day.
    done = [e.id for e in events if not failed or as_utc(e.updated_at) < now - timedelta(days=1)]
    # Keep updated_at: a free account can read it, and a change here would point at these events.
    db.execute(
        update(Event)
        .where(Event.id.in_(done))
        .values(plus_announced_at=now, updated_at=Event.updated_at)
        .execution_options(synchronize_session=False)
    )
    db.commit()
    return sent


def _new_offers_email(events: list[Event]) -> tuple[str, str]:
    count = len(events)
    noun = "new event" if count == 1 else "new events"
    listed = "\n\n".join(_event_lines(event) for event in events[:_EVENTS_PER_EMAIL])
    more = f"\n\nAnd {count - _EVENTS_PER_EMAIL} more on the map." if count > _EVENTS_PER_EMAIL else ""
    return (
        f"Functional Box: {count} {noun} with free food or drinks near you",
        f"{listed}{more}\n\n"
        f"Open the map: {_web('explore')}\n\n"
        "You get this e-mail because you have fbx Plus. "
        f"To stop it, remove your address: {_web('plus')}",
    )


def _event_lines(event: Event) -> str:
    starts = as_utc(event.starts_at).astimezone(ZoneInfo(event.timezone))
    when = _day(starts) if event.is_all_day else f"{_day(starts)}, {starts:%H:%M}"
    kinds = " and ".join(
        label for flag, label in ((event.free_food, "free food"), (event.free_drink, "free drinks")) if flag
    )
    lines = [event.name, f"{when}, {event.location}" if event.location else when, kinds.capitalize()]
    if event.free_offer:
        lines.append(event.free_offer)
    return "\n".join(_one_line(line) for line in lines)


def _one_line(text: str) -> str:
    """Organizer text goes to other people's inboxes, so it carries no links."""
    line = " ".join(_LINK.sub("", text).split())
    return line if len(line) <= 200 else f"{line[:199]}…"


def _send_once(db: Session, keys: list[str], to: str | None, subject: str, body: str) -> bool:
    """A failed send rolls the keys back, so the next attempt sends it."""
    if to is None or db.scalar(select(PlusNotice.key).where(PlusNotice.key.in_(keys)).limit(1)):
        return False
    try:
        db.add_all(PlusNotice(key=key) for key in keys)
        db.flush()
        send_email(to, subject, body)
        db.commit()
    except IntegrityError:
        db.rollback()
        return False
    except Exception:
        db.rollback()
        raise
    return True


def _plan(subscription: PlusSubscription) -> str:
    return "yearly" if subscription.interval == "year" else "monthly"


def _amount(invoice: dict, field: str) -> str:
    return f"{(invoice.get('currency') or 'chf').upper()} {(invoice.get(field) or 0) / 100:.2f}"


def _day(value: datetime | None) -> str:
    return f"{value.day} {value:%B %Y}" if value else "the end of the paid period"


def _web(page: str) -> str:
    return f"{get_settings().public_web_url.rstrip('/')}/{page}"
