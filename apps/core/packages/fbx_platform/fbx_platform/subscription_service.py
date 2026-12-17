"""Business rules for subscriptions and businesses."""

from __future__ import annotations

import uuid

from fastapi import HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from fbx_platform.models import (
    MAX_BUSINESSES_PER_PARTNER,
    MAX_PLANS_PER_BUSINESS,
    Business,
    BusinessJoinRequest,
    BusinessMembership,
    BusinessSubscription,
    BusinessSubscriptionPlan,
    JoinRequestStatus,
    MembershipStatus,
    PlatformSubscription,
    PlatformSubscriptionKind,
    SubscriptionStatus,
    User,
    UserRole,
)


def count_owned_businesses(db: Session, owner_id: str) -> int:
    return db.scalar(
        select(func.count()).select_from(Business).where(Business.owner_id == owner_id)
    ) or 0


def count_active_plans(db: Session, business_id: uuid.UUID) -> int:
    return (
        db.scalar(
            select(func.count())
            .select_from(BusinessSubscriptionPlan)
            .where(
                BusinessSubscriptionPlan.business_id == business_id,
                BusinessSubscriptionPlan.is_active.is_(True),
            )
        )
        or 0
    )


def require_partner_with_active_platform_sub(db: Session, user: User) -> None:
    if user.role != UserRole.partner:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Partner role required",
        )
    active = db.scalar(
        select(PlatformSubscription).where(
            PlatformSubscription.user_id == user.id,
            PlatformSubscription.kind == PlatformSubscriptionKind.partner,
            PlatformSubscription.status == SubscriptionStatus.active,
        )
    )
    if active is None:
        raise HTTPException(
            status_code=status.HTTP_402_PAYMENT_REQUIRED,
            detail="Active Partner platform subscription required",
        )


def assert_can_create_business(db: Session, user: User) -> None:
    require_partner_with_active_platform_sub(db, user)
    if count_owned_businesses(db, user.id) >= MAX_BUSINESSES_PER_PARTNER:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"Maximum {MAX_BUSINESSES_PER_PARTNER} businesses per Partner",
        )


def assert_can_create_plan(db: Session, business_id: uuid.UUID) -> None:
    if count_active_plans(db, business_id) >= MAX_PLANS_PER_BUSINESS:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"Maximum {MAX_PLANS_PER_BUSINESS} active plans per business",
        )


def get_business_or_404(db: Session, business_id: uuid.UUID) -> Business:
    business = db.get(Business, business_id)
    if business is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Business not found")
    return business


def assert_business_owner(business: Business, user: User) -> None:
    if business.owner_id != user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not business owner")


def assert_business_verified(business: Business) -> None:
    if not business.is_verified:
        raise HTTPException(
            status_code=status.HTTP_402_PAYMENT_REQUIRED,
            detail="Business subscription required — complete $49 checkout first",
        )


def assert_connect_ready(business: Business) -> None:
    if not business.stripe_connect_account_id or not business.connect_onboarding_complete:
        raise HTTPException(
            status_code=status.HTTP_402_PAYMENT_REQUIRED,
            detail="Complete Stripe Connect onboarding first",
        )


def get_active_platform_subscription(db: Session, user_id: str) -> PlatformSubscription | None:
    return db.scalar(
        select(PlatformSubscription)
        .where(
            PlatformSubscription.user_id == user_id,
            PlatformSubscription.kind == PlatformSubscriptionKind.partner,
            PlatformSubscription.status == SubscriptionStatus.active,
        )
        .order_by(PlatformSubscription.created_at.desc())
    )


def get_business_subscription(db: Session, business_id: uuid.UUID) -> BusinessSubscription | None:
    return db.scalar(
        select(BusinessSubscription).where(BusinessSubscription.business_id == business_id)
    )


def has_active_memberships(db: Session, business_id: uuid.UUID) -> bool:
    count = db.scalar(
        select(func.count())
        .select_from(BusinessMembership)
        .where(
            BusinessMembership.business_id == business_id,
            BusinessMembership.status == MembershipStatus.active,
        )
    )
    return (count or 0) > 0


def get_pending_join_request(
    db: Session, business_id: uuid.UUID, user_id: str
) -> BusinessJoinRequest | None:
    return db.scalar(
        select(BusinessJoinRequest).where(
            BusinessJoinRequest.business_id == business_id,
            BusinessJoinRequest.user_id == user_id,
            BusinessJoinRequest.status == JoinRequestStatus.pending,
        )
    )
