"""Enrich membership rows with plan and member display fields."""

from __future__ import annotations

from sqlalchemy.orm import Session

from apps.fbx_api.schemas import MembershipResponse
from fbx_platform.models import (
    Business,
    BusinessMembership,
    BusinessSubscriptionPlan,
    User,
)


def membership_to_response(db: Session, membership: BusinessMembership) -> MembershipResponse:
    plan_name: str | None = None
    plan_amount_cents: int | None = None
    if membership.plan_id:
        plan = db.get(BusinessSubscriptionPlan, membership.plan_id)
        if plan:
            plan_name = plan.name
            plan_amount_cents = plan.amount_cents

    business_title: str | None = None
    business = db.get(Business, membership.business_id)
    if business:
        business_title = business.title

    member_display_name: str | None = None
    member_email: str | None = membership.external_email
    if membership.member_user_id:
        member = db.get(User, membership.member_user_id)
        if member:
            member_display_name = member.display_name
            member_email = member.email or member_email

    return MembershipResponse(
        id=membership.id,
        business_id=membership.business_id,
        plan_id=membership.plan_id,
        member_user_id=membership.member_user_id,
        external_email=membership.external_email,
        status=membership.status,
        created_at=membership.created_at,
        updated_at=membership.updated_at,
        plan_name=plan_name,
        plan_amount_cents=plan_amount_cents,
        business_title=business_title,
        member_display_name=member_display_name,
        member_email=member_email,
    )
