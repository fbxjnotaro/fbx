"""Closing an account: the owner asks, types a code from the e-mail, and the data is deleted at once.

What goes, what stays and why: concepts/account-closure.md.
"""

from __future__ import annotations

import hmac
import logging
import secrets
from datetime import datetime, timedelta
from typing import NamedTuple

from fastapi import HTTPException, status
from sqlalchemy import delete, exists, func, or_, select, update
from sqlalchemy.orm import Session

from fbx_platform import account_closure_mail
from fbx_platform.auth import utcnow
from fbx_platform.event_expiry import as_utc
from fbx_platform.models import (
    AccountClosure,
    Business,
    BusinessJoinRequest,
    BusinessMembership,
    BusinessSubscription,
    ClosedAccount,
    ConnectSeller,
    EmailVerification,
    Event,
    EventPayment,
    GoogleIdentity,
    GoogleLogin,
    MembershipStatus,
    Order,
    PasswordReset,
    PlatformSubscription,
    PlusNotice,
    PlusSubscription,
    RecoveryCode,
    Reservation,
    SecondFactor,
    SecondFactorSetup,
    User,
    UserProfile,
    UserRole,
    UserSession,
    UserStatus,
)
from fbx_platform.plus import current_subscription, is_active
from fbx_platform.plus_billing import LIVE_STATUSES, end_all_payments
from fbx_platform.rate_limit import check_rate_limit
from fbx_platform.reservations import people_wait_for
from fbx_platform.security import hash_token
from fbx_platform.ticket_orders import end_orders, upcoming_tickets

logger = logging.getLogger(__name__)

CODE_MINUTES = 15
EMAILS_PER_HOUR = 5
MAX_FAILED_ATTEMPTS = 5
# Longer than any backup is kept: deploy/backup.sh allows 89 days at most.
REMEMBER_DAYS = 90

# Rows that only describe the person. Payment records are handled in `_erase`.
_PERSONAL = (
    UserSession,
    SecondFactor,
    SecondFactorSetup,
    RecoveryCode,
    EmailVerification,
    PasswordReset,
    GoogleIdentity,
    BusinessJoinRequest,
    Reservation,
    AccountClosure,
    UserProfile,
)


class Preview(NamedTuple):
    blocked_by: str | None
    events: int
    plus: bool
    plus_paid_until: datetime | None
    tickets: int
    payments: bool


def preview(db: Session, user: User) -> Preview:
    events = db.scalar(select(func.count()).select_from(Event).where(Event.owner_id == user.id))
    subscription = current_subscription(db, user.id)
    paid_until = None
    if subscription is not None and is_active(subscription) and subscription.current_period_end:
        paid_until = as_utc(subscription.current_period_end)
    has_plus = subscription is not None
    bought = select(Order.id).where(Order.buyer_id == user.id, Order.status == "paid").limit(1)
    return Preview(
        blocked_by(db, user),
        events,
        has_plus,
        paid_until,
        tickets=upcoming_tickets(db, user.id),
        payments=has_plus or db.scalar(bought) is not None,
    )


def blocked_by(db: Session, user: User) -> str | None:
    """Accounts whose end would hurt someone else or lose money. fbx closes those by hand."""
    if user.role == UserRole.admin:
        return "admin"
    if user.email is None:
        return "no_email"
    in_use = or_(
        Business.stripe_connect_account_id.isnot(None),
        exists().where(ConnectSeller.business_id == Business.id),
        exists().where(BusinessSubscription.business_id == Business.id),
        exists().where(BusinessMembership.business_id == Business.id),
        exists().where(EventPayment.business_id == Business.id),
    )
    if db.scalar(select(Business.id).where(Business.owner_id == user.id, in_use).limit(1)):
        return "business"
    # Others would lose a place they may have paid the organizer for.
    if people_wait_for(db, user.id):
        return "business"
    # Paid to the business's own Stripe account, which this account cannot cancel for it.
    paid_membership = select(BusinessMembership.id).where(
        BusinessMembership.member_user_id == user.id,
        BusinessMembership.stripe_subscription_id.isnot(None),
        BusinessMembership.status != MembershipStatus.canceled,
    )
    if db.scalar(paid_membership.limit(1)):
        return "membership"
    return None


def start(db: Session, user: User, locale: str) -> None:
    """The code goes to the inbox, so an open browser or a stolen password alone deletes nothing."""
    user = _lock(db, user)
    _assert_may_close(db, user)
    if not check_rate_limit(f"account-closure-email:{user.id}", EMAILS_PER_HOUR, 3600):
        raise HTTPException(status.HTTP_429_TOO_MANY_REQUESTS, detail="too_many_emails")
    code = f"{secrets.randbelow(10**6):06d}"
    db.merge(
        AccountClosure(
            user_id=user.id,
            code_hash=_code_hash(user, code),
            failed_attempts=0,
            expires_at=utcnow() + timedelta(minutes=CODE_MINUTES),
        )
    )
    db.commit()
    account_closure_mail.send_code(user.email, locale, code, CODE_MINUTES)


def confirm(db: Session, user: User, code: str, locale: str) -> None:
    """Stripe first: if it fails, nothing is deleted and the same code works again."""
    user = _lock(db, user)
    _assert_may_close(db, user)
    closure = db.get(AccountClosure, user.id, populate_existing=True)
    if closure is None or as_utc(closure.expires_at) <= utcnow():
        raise HTTPException(status.HTTP_400_BAD_REQUEST, detail="code_expired")
    if not hmac.compare_digest(closure.code_hash, _code_hash(user, "".join(code.split()))):
        closure.failed_attempts += 1
        if closure.failed_attempts >= MAX_FAILED_ATTEMPTS:
            db.delete(closure)
        db.commit()
        raise HTTPException(status.HTTP_400_BAD_REQUEST, detail="code_invalid")

    user_id, email = user.id, user.email
    had_plus = current_subscription(db, user_id) is not None
    end_orders(db, user_id)
    end_all_payments(db, user)
    keeps_payments = _erase(db, user_id, email)
    _remember(db, user_id)
    db.commit()
    logger.info("Closed account %s at the request of its owner", user_id)
    try:
        account_closure_mail.send_done(email, locale, had_plus, keeps_payments)
    except Exception:
        # The account is gone, so a failing mail service must not look like a failed closure.
        logger.exception("Could not send the last e-mail of a closed account")


def erase_again(db: Session, user_ids: list[str]) -> tuple[int, list[str]]:
    """After a restored backup: delete the accounts that were closed since it was made.

    Their payments already ended at Stripe when they were closed. Returns how many were deleted, and
    the ids to settle by hand because someone else depends on them in the restored data.
    """
    erased, by_hand = 0, []
    for user_id in user_ids:
        user = db.get(User, user_id)
        if user is not None and user.status != UserStatus.deleted:
            if blocked_by(db, user) is not None:
                by_hand.append(user_id)
                continue
            db.execute(
                update(PlusSubscription)
                .where(PlusSubscription.user_id == user_id, PlusSubscription.status.in_(LIVE_STATUSES))
                .values(status="canceled")
            )
            _erase(db, user_id, user.email)
            erased += 1
        _remember(db, user_id)
        db.commit()
    return erased, by_hand


def _remember(db: Session, user_id: str) -> None:
    now = utcnow()
    db.execute(delete(ClosedAccount).where(ClosedAccount.closed_at < now - timedelta(days=REMEMBER_DAYS)))
    db.merge(ClosedAccount(user_id=user_id, closed_at=now))


def _erase(db: Session, user_id: str, email: str) -> bool:
    """Every statement names this one user. True when payment records, and so the bare row, stay."""

    def remove(model: type, *where) -> None:
        db.execute(delete(model).where(*where).execution_options(synchronize_session=False))

    # Google attempts hold the address and the account number, but no link to the user.
    subjects = select(GoogleIdentity.subject).where(GoogleIdentity.user_id == user_id)
    remove(GoogleLogin, or_(GoogleLogin.email == email, GoogleLogin.subject.in_(subjects)))
    remove(PlusNotice, PlusNotice.key.startswith(f"new:{user_id}:", autoescape=True))
    remove(Event, Event.owner_id == user_id)
    # Only unused ones are left here, see `blocked_by`.
    remove(Business, Business.owner_id == user_id)
    remove(
        BusinessMembership,
        BusinessMembership.member_user_id == user_id,
        BusinessMembership.stripe_subscription_id.is_(None),
    )
    remove(
        PlatformSubscription,
        PlatformSubscription.user_id == user_id,
        PlatformSubscription.stripe_subscription_id.is_(None),
    )
    # Never paid. A pending one is kept: its payment may still be on the way.
    remove(Order, Order.buyer_id == user_id, Order.status == "canceled")
    for model in _PERSONAL:
        remove(model, model.user_id == user_id)

    if not _has_payment_records(db, user_id):
        remove(User, User.id == user_id)
        return False
    db.execute(
        update(BusinessMembership)
        .where(BusinessMembership.member_user_id == user_id)
        .values(external_email=None)
        .execution_options(synchronize_session=False)
    )
    db.execute(
        update(User)
        .where(User.id == user_id)
        .values(
            email=None,
            password_hash=None,
            email_verified_at=None,
            display_name=None,
            photo_url=None,
            preferred_locale=None,
            role=UserRole.common,
            status=UserStatus.deleted,
        )
        .execution_options(synchronize_session=False)
    )
    return True


def _has_payment_records(db: Session, user_id: str) -> bool:
    """Swiss law wants these for ten years (CO 958f). They hold Stripe numbers, no name or address."""
    records = (
        select(PlusSubscription.stripe_subscription_id).where(
            PlusSubscription.user_id == user_id,
            PlusSubscription.status.notin_(("incomplete", "incomplete_expired")),
        ),
        select(PlatformSubscription.id).where(PlatformSubscription.user_id == user_id),
        select(BusinessMembership.id).where(BusinessMembership.member_user_id == user_id),
        select(EventPayment.id).where(EventPayment.buyer_id == user_id),
        select(Order.id).where(Order.buyer_id == user_id),
    )
    return any(db.scalar(record.limit(1)) is not None for record in records)


def _lock(db: Session, user: User) -> User:
    """One closure at a time, and no payment or webhook for this account in the middle of it."""
    locked = db.get(User, user.id, with_for_update=True, populate_existing=True)
    if locked is None or locked.status != UserStatus.active:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, detail="not_authenticated")
    return locked


def _assert_may_close(db: Session, user: User) -> None:
    reason = blocked_by(db, user)
    if reason is not None:
        raise HTTPException(status.HTTP_409_CONFLICT, detail=f"closure_blocked_{reason}")


def _code_hash(user: User, code: str) -> str:
    return hash_token(f"close-account:{user.id}:{code}")
