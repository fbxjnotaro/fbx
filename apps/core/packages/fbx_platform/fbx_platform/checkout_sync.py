"""Apply Stripe Checkout session results to Postgres (webhook + client confirm)."""

from __future__ import annotations

import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session

from fbx_platform.event_payment_service import apply_event_ticket_payment
from fbx_platform.models import (
    Business,
    BusinessMembership,
    BusinessSubscription,
    MembershipStatus,
    PlatformSubscription,
    PlatformSubscriptionKind,
    SubscriptionStatus,
    User,
    UserRole,
)


def apply_checkout_session_completed(db: Session, session: dict) -> None:
    """Mirror Stripe ``checkout.session.completed`` handling."""
    metadata = session.get("metadata") or {}
    kind = metadata.get("fbx_checkout_kind")
    subscription_id = session.get("subscription")
    customer_id = session.get("customer")

    if kind == "platform_partner":
        user_id = metadata.get("fbx_user_id")
        if not user_id:
            return
        user = db.get(User, user_id)
        if user is None:
            return
        if user.role != UserRole.admin:
            user.role = UserRole.partner
        if customer_id:
            user.stripe_customer_id = str(customer_id)

        existing = db.scalar(
            select(PlatformSubscription).where(
                PlatformSubscription.user_id == user_id,
                PlatformSubscription.kind == PlatformSubscriptionKind.partner,
            )
        )
        if existing is None:
            existing = PlatformSubscription(
                user_id=user_id,
                kind=PlatformSubscriptionKind.partner,
            )
            db.add(existing)
        existing.stripe_subscription_id = subscription_id
        existing.status = SubscriptionStatus.active
        db.commit()
        return

    if kind == "business_entity":
        business_id = metadata.get("fbx_business_id")
        if not business_id:
            return
        biz_sub = db.scalar(
            select(BusinessSubscription).where(
                BusinessSubscription.business_id == uuid.UUID(business_id)
            )
        )
        if biz_sub is None:
            biz_sub = BusinessSubscription(business_id=uuid.UUID(business_id))
            db.add(biz_sub)
        biz_sub.stripe_subscription_id = subscription_id
        biz_sub.status = SubscriptionStatus.active
        business = db.get(Business, uuid.UUID(business_id))
        if business:
            business.is_verified = True
        db.commit()
        return

    if kind == "business_plan":
        plan_id = metadata.get("fbx_plan_id")
        user_id = metadata.get("fbx_user_id")
        business_id = metadata.get("fbx_business_id")
        if not plan_id or not user_id or not business_id:
            return
        membership = BusinessMembership(
            business_id=uuid.UUID(business_id),
            plan_id=uuid.UUID(plan_id),
            member_user_id=user_id,
            stripe_subscription_id=subscription_id,
            status=MembershipStatus.active,
        )
        db.add(membership)
        db.commit()
        return

    if kind == "event_ticket":
        apply_event_ticket_payment(db, session=session)


def checkout_session_is_paid(session: dict) -> bool:
    """True when Checkout Session reflects a completed payment."""
    status = session.get("status")
    payment_status = session.get("payment_status")
    return status == "complete" and payment_status == "paid"
