import uuid

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from apps.fbx_api.deps import get_current_user, get_owned_business, require_partner
from apps.fbx_api.membership_helpers import membership_to_response
from apps.fbx_api.schemas import (
    BusinessCheckoutConfirmResponse,
    BusinessCreate,
    BusinessOverviewItem,
    BusinessPlanCreate,
    BusinessPlanResponse,
    BusinessPlanUpdate,
    BusinessResponse,
    BusinessSubscriptionSummary,
    BusinessUpdate,
    CheckoutConfirmRequest,
    CheckoutResponse,
    ConnectOnboardResponse,
    ConnectStatusResponse,
    JoinRequestResponse,
    MembershipCreate,
    MembershipResponse,
    PaginatedResponse,
    PartnerOverviewResponse,
    PlanCheckoutConfirmResponse,
)
from fbx_platform.config import get_settings
from fbx_platform.database import get_db
from fbx_platform.models import (
    Business,
    BusinessJoinRequest,
    BusinessMembership,
    BusinessSubscription,
    BusinessSubscriptionPlan,
    ConnectSeller,
    JoinRequestStatus,
    MembershipStatus,
    User,
)
from fbx_platform.checkout_sync import apply_checkout_session_completed, checkout_session_is_paid
from fbx_platform.stripe_service import (
    create_checkout_session,
    create_connect_account,
    create_connect_onboarding_link,
    create_product_and_price,
    ensure_customer,
    get_connect_account_balance,
    get_connect_account_status,
    retrieve_checkout_session,
)
from fbx_platform.fee_service import get_platform_fee_percent
from fbx_platform.subscription_service import (
    assert_business_verified,
    assert_can_create_business,
    assert_can_create_plan,
    assert_connect_ready,
    get_business_or_404,
    get_business_subscription,
    has_active_memberships,
    get_pending_join_request,
)

router = APIRouter(prefix="/businesses", tags=["businesses"])

BUSINESS_ENTITY_CENTS = 4900


def _business_to_response(db: Session, business: Business) -> BusinessResponse:
    sub = get_business_subscription(db, business.id)
    sub_summary = None
    if sub:
        sub_summary = BusinessSubscriptionSummary(
            status=sub.status,
            current_period_end=sub.current_period_end,
        )
    owner = db.get(User, business.owner_id)
    fee_percent = get_platform_fee_percent(owner.role) if owner else None
    return BusinessResponse(
        id=business.id,
        owner_id=business.owner_id,
        title=business.title,
        description=business.description,
        email=business.email,
        bank_name=business.bank_name,
        swift_code=business.swift_code,
        iban=business.iban,
        is_verified=business.is_verified,
        connect_onboarding_complete=business.connect_onboarding_complete,
        country=business.country,
        entity_type=business.entity_type,
        connect_onboarding_mode=business.connect_onboarding_mode,
        connect_wizard_step=business.connect_wizard_step,
        event_fee_display_mode=business.event_fee_display_mode,
        platform_fee_percent=fee_percent,
        subscription=sub_summary,
        created_at=business.created_at,
        updated_at=business.updated_at,
    )


def _plan_to_response(plan: BusinessSubscriptionPlan) -> BusinessPlanResponse:
    return BusinessPlanResponse(
        id=plan.id,
        business_id=plan.business_id,
        name=plan.name,
        description=plan.description,
        amount_cents=plan.amount_cents,
        currency=plan.currency,
        interval=plan.interval,
        is_active=plan.is_active,
        stripe_product_id=plan.stripe_product_id,
        stripe_price_id=plan.stripe_price_id,
        created_at=plan.created_at,
        updated_at=plan.updated_at,
    )


@router.get("", response_model=PaginatedResponse)
def list_businesses(
    mine: bool = Query(True),
    limit: int = Query(50, ge=1, le=100),
    offset: int = Query(0, ge=0),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> PaginatedResponse:
    stmt = select(Business)
    if mine:
        stmt = stmt.where(Business.owner_id == user.id)
    else:
        stmt = stmt.where(Business.is_verified.is_(True))

    count_stmt = select(func.count()).select_from(Business)
    if mine:
        count_stmt = count_stmt.where(Business.owner_id == user.id)
    else:
        count_stmt = count_stmt.where(Business.is_verified.is_(True))
    total = db.scalar(count_stmt) or 0
    businesses = db.scalars(stmt.order_by(Business.created_at.desc()).limit(limit).offset(offset)).all()
    items = [_business_to_response(db, b) for b in businesses]
    return PaginatedResponse(items=items, total=total, limit=limit, offset=offset)


@router.get("/partner-overview", response_model=PartnerOverviewResponse)
def partner_overview(
    user: User = Depends(require_partner),
    db: Session = Depends(get_db),
) -> PartnerOverviewResponse:
    """Aggregate ERP metrics for all owned businesses (up to 3)."""
    businesses = db.scalars(
        select(Business).where(Business.owner_id == user.id).order_by(Business.created_at.asc())
    ).all()

    items: list[BusinessOverviewItem] = []
    total_mrr = 0
    total_members = 0
    total_active = 0
    total_requests = 0
    total_available: int | None = 0
    total_pending: int | None = 0
    has_balance = False

    for business in businesses:
        member_rows = db.scalars(
            select(BusinessMembership).where(BusinessMembership.business_id == business.id)
        ).all()
        member_count = len(member_rows)
        active_members = sum(1 for m in member_rows if m.status == MembershipStatus.active)
        pending_requests = (
            db.scalar(
                select(func.count())
                .select_from(BusinessJoinRequest)
                .where(
                    BusinessJoinRequest.business_id == business.id,
                    BusinessJoinRequest.status == JoinRequestStatus.pending,
                )
            )
            or 0
        )
        plan_count = (
            db.scalar(
                select(func.count())
                .select_from(BusinessSubscriptionPlan)
                .where(
                    BusinessSubscriptionPlan.business_id == business.id,
                    BusinessSubscriptionPlan.is_active.is_(True),
                )
            )
            or 0
        )

        mrr_cents = 0
        for m in member_rows:
            if m.status != MembershipStatus.active or m.plan_id is None:
                continue
            plan = db.get(BusinessSubscriptionPlan, m.plan_id)
            if plan:
                mrr_cents += plan.amount_cents

        charges_enabled = False
        payouts_enabled = False
        stripe_available: int | None = None
        stripe_pending: int | None = None

        if business.stripe_connect_account_id:
            try:
                status = get_connect_account_status(business.stripe_connect_account_id)
                charges_enabled = status.charges_enabled
                payouts_enabled = status.payouts_enabled
            except Exception:
                pass
            if business.connect_onboarding_complete:
                try:
                    bal = get_connect_account_balance(business.stripe_connect_account_id)
                    stripe_available = bal["available_cents"]
                    stripe_pending = bal["pending_cents"]
                    has_balance = True
                    total_available = (total_available or 0) + stripe_available
                    total_pending = (total_pending or 0) + stripe_pending
                except Exception:
                    stripe_available = None
                    stripe_pending = None

        items.append(
            BusinessOverviewItem(
                id=business.id,
                title=business.title,
                email=business.email,
                is_verified=business.is_verified,
                connect_onboarding_complete=business.connect_onboarding_complete,
                charges_enabled=charges_enabled,
                payouts_enabled=payouts_enabled,
                member_count=member_count,
                active_members=active_members,
                pending_requests=pending_requests,
                mrr_cents=mrr_cents,
                plan_count=plan_count,
                stripe_available_cents=stripe_available,
                stripe_pending_cents=stripe_pending,
            )
        )
        total_mrr += mrr_cents
        total_members += member_count
        total_active += active_members
        total_requests += pending_requests

    return PartnerOverviewResponse(
        businesses=items,
        total_mrr_cents=total_mrr,
        total_members=total_members,
        total_active_members=total_active,
        total_pending_requests=total_requests,
        total_stripe_available_cents=total_available if has_balance else None,
        total_stripe_pending_cents=total_pending if has_balance else None,
    )


@router.get("/{business_id}", response_model=BusinessResponse)
def get_business(
    business_id: uuid.UUID,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> BusinessResponse:
    business = get_business_or_404(db, business_id)
    if business.owner_id != user.id:
        member = db.scalar(
            select(BusinessMembership).where(
                BusinessMembership.business_id == business_id,
                BusinessMembership.member_user_id == user.id,
                BusinessMembership.status == MembershipStatus.active,
            )
        )
        if member is None and not business.is_verified:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not allowed")
    return _business_to_response(db, business)


@router.post("", response_model=BusinessResponse, status_code=status.HTTP_201_CREATED)
def create_business(
    body: BusinessCreate,
    user: User = Depends(require_partner),
    db: Session = Depends(get_db),
) -> BusinessResponse:
    assert_can_create_business(db, user)
    existing = db.scalar(select(Business).where(Business.email == body.email))
    if existing:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Business email already used")

    business = Business(
        owner_id=user.id,
        title=body.title,
        description=body.description,
        email=body.email,
    )
    db.add(business)
    db.flush()
    db.add(BusinessSubscription(business_id=business.id))
    db.commit()
    db.refresh(business)
    return _business_to_response(db, business)


@router.patch("/{business_id}", response_model=BusinessResponse)
def update_business(
    business_id: uuid.UUID,
    body: BusinessUpdate,
    business: Business = Depends(get_owned_business),
    db: Session = Depends(get_db),
) -> BusinessResponse:
    data = body.model_dump(exclude_unset=True)
    if "email" in data and data["email"] != business.email:
        existing = db.scalar(
            select(Business).where(
                Business.email == data["email"],
                Business.id != business.id,
            )
        )
        if existing:
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Business email already used")

    for key, value in data.items():
        setattr(business, key, value)
    db.commit()
    db.refresh(business)
    return _business_to_response(db, business)


@router.delete("/{business_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_business(
    business_id: uuid.UUID,
    business: Business = Depends(get_owned_business),
    db: Session = Depends(get_db),
) -> None:
    if has_active_memberships(db, business.id):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Cannot delete business with active memberships",
        )
    if db.get(ConnectSeller, business.id) is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Cannot delete a business with a seller account",
        )
    db.delete(business)
    db.commit()


@router.post("/{business_id}/checkout", response_model=CheckoutResponse)
def business_checkout(
    business_id: uuid.UUID,
    business: Business = Depends(get_owned_business),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> CheckoutResponse:
    settings = get_settings()
    customer_id = ensure_customer(user.stripe_customer_id, user.email, user.id)
    if user.stripe_customer_id != customer_id:
        user.stripe_customer_id = customer_id
        db.commit()

    session = create_checkout_session(
        customer_id=customer_id,
        price_id=settings.stripe_business_price_id,
        amount_cents=BUSINESS_ENTITY_CENTS,
        mode="subscription",
        return_url=settings.stripe_checkout_return_url,
        metadata={
            "fbx_checkout_kind": "business_entity",
            "fbx_business_id": str(business.id),
            "fbx_user_id": user.id,
            "product_name": f"FBX Business — {business.title}",
        },
    )
    return CheckoutResponse(
        session_id=session["id"],
        client_secret=session["client_secret"],
        checkout_url=session.get("url"),
    )


@router.post("/{business_id}/checkout/confirm", response_model=BusinessCheckoutConfirmResponse)
def confirm_business_checkout(
    business_id: uuid.UUID,
    body: CheckoutConfirmRequest,
    business: Business = Depends(get_owned_business),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> BusinessCheckoutConfirmResponse:
    """Sync business entity subscription after embedded Checkout completes."""
    session = retrieve_checkout_session(body.session_id)
    if not checkout_session_is_paid(session):
        raise HTTPException(
            status_code=status.HTTP_402_PAYMENT_REQUIRED,
            detail="Checkout session is not paid",
        )

    metadata = session.get("metadata") or {}
    if metadata.get("fbx_checkout_kind") != "business_entity":
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Not a business entity checkout session",
        )
    session_business_id = metadata.get("fbx_business_id")
    if session_business_id and session_business_id != str(business.id):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Checkout session does not belong to this business",
        )
    owner_id = metadata.get("fbx_user_id")
    if owner_id and owner_id != user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Checkout session does not belong to current user",
        )

    apply_checkout_session_completed(db, session)
    db.refresh(business)
    sub = get_business_subscription(db, business.id)
    subscription_summary = None
    if sub:
        subscription_summary = BusinessSubscriptionSummary(
            status=sub.status,
            current_period_end=sub.current_period_end,
        )
    return BusinessCheckoutConfirmResponse(
        is_verified=business.is_verified,
        subscription=subscription_summary,
    )


@router.get("/{business_id}/subscription", response_model=BusinessSubscriptionSummary)
def get_business_subscription_status(
    business_id: uuid.UUID,
    business: Business = Depends(get_owned_business),
    db: Session = Depends(get_db),
) -> BusinessSubscriptionSummary:
    sub = get_business_subscription(db, business.id)
    if sub is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="No subscription record")
    return BusinessSubscriptionSummary(status=sub.status, current_period_end=sub.current_period_end)


# --- Plans ---


@router.get("/{business_id}/plans", response_model=PaginatedResponse)
def list_plans(
    business_id: uuid.UUID,
    active_only: bool = Query(False),
    limit: int = Query(50, ge=1, le=100),
    offset: int = Query(0, ge=0),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> PaginatedResponse:
    business = get_business_or_404(db, business_id)
    if business.owner_id != user.id and not business.is_verified:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not allowed")

    stmt = select(BusinessSubscriptionPlan).where(BusinessSubscriptionPlan.business_id == business_id)
    if active_only:
        stmt = stmt.where(BusinessSubscriptionPlan.is_active.is_(True))
    total = (
        db.scalar(
            select(func.count())
            .select_from(BusinessSubscriptionPlan)
            .where(BusinessSubscriptionPlan.business_id == business_id)
        )
        or 0
    )
    if active_only:
        total = (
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
    plans = db.scalars(stmt.order_by(BusinessSubscriptionPlan.created_at.desc()).limit(limit).offset(offset)).all()
    items = [_plan_to_response(p) for p in plans]
    return PaginatedResponse(items=items, total=total, limit=limit, offset=offset)


@router.post("/{business_id}/plans", response_model=BusinessPlanResponse, status_code=status.HTTP_201_CREATED)
def create_plan(
    business_id: uuid.UUID,
    body: BusinessPlanCreate,
    business: Business = Depends(get_owned_business),
    db: Session = Depends(get_db),
) -> BusinessPlanResponse:
    assert_business_verified(business)
    assert_connect_ready(business)
    assert_can_create_plan(db, business.id)

    product_id, price_id = create_product_and_price(
        name=body.name,
        description=body.description,
        amount_cents=body.amount_cents,
        interval=body.interval,
        connect_account_id=business.stripe_connect_account_id,
    )
    plan = BusinessSubscriptionPlan(
        business_id=business.id,
        name=body.name,
        description=body.description,
        amount_cents=body.amount_cents,
        currency=body.currency,
        interval=body.interval,
        stripe_product_id=product_id,
        stripe_price_id=price_id,
    )
    db.add(plan)
    db.commit()
    db.refresh(plan)
    return _plan_to_response(plan)


@router.patch("/{business_id}/plans/{plan_id}", response_model=BusinessPlanResponse)
def update_plan(
    business_id: uuid.UUID,
    plan_id: uuid.UUID,
    body: BusinessPlanUpdate,
    business: Business = Depends(get_owned_business),
    db: Session = Depends(get_db),
) -> BusinessPlanResponse:
    plan = db.get(BusinessSubscriptionPlan, plan_id)
    if plan is None or plan.business_id != business.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Plan not found")

    data = body.model_dump(exclude_unset=True)
    for key, value in data.items():
        setattr(plan, key, value)
    db.commit()
    db.refresh(plan)
    return _plan_to_response(plan)


@router.delete("/{business_id}/plans/{plan_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_plan(
    business_id: uuid.UUID,
    plan_id: uuid.UUID,
    business: Business = Depends(get_owned_business),
    db: Session = Depends(get_db),
) -> None:
    plan = db.get(BusinessSubscriptionPlan, plan_id)
    if plan is None or plan.business_id != business.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Plan not found")
    plan.is_active = False
    db.commit()


@router.post("/{business_id}/plans/{plan_id}/checkout", response_model=CheckoutResponse)
def plan_checkout(
    business_id: uuid.UUID,
    plan_id: uuid.UUID,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> CheckoutResponse:
    business = get_business_or_404(db, business_id)
    assert_business_verified(business)
    assert_connect_ready(business)
    plan = db.get(BusinessSubscriptionPlan, plan_id)
    if plan is None or plan.business_id != business.id or not plan.is_active:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Plan not found")

    settings = get_settings()
    customer_id = ensure_customer(user.stripe_customer_id, user.email, user.id)
    if user.stripe_customer_id != customer_id:
        user.stripe_customer_id = customer_id
        db.commit()

    session = create_checkout_session(
        customer_id=customer_id,
        price_id=plan.stripe_price_id,
        amount_cents=plan.amount_cents,
        mode="subscription",
        return_url=settings.stripe_plan_return_url,
        metadata={
            "fbx_checkout_kind": "business_plan",
            "fbx_business_id": str(business.id),
            "fbx_plan_id": str(plan.id),
            "fbx_user_id": user.id,
            "product_name": plan.name,
        },
        connect_account_id=business.stripe_connect_account_id,
    )
    return CheckoutResponse(
        session_id=session["id"],
        client_secret=session["client_secret"],
        checkout_url=session.get("url"),
    )


@router.post(
    "/{business_id}/plans/{plan_id}/checkout/confirm",
    response_model=PlanCheckoutConfirmResponse,
)
def confirm_plan_checkout(
    business_id: uuid.UUID,
    plan_id: uuid.UUID,
    body: CheckoutConfirmRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> PlanCheckoutConfirmResponse:
    """Sync plan membership after embedded Checkout completes."""
    business = get_business_or_404(db, business_id)
    plan = db.get(BusinessSubscriptionPlan, plan_id)
    if plan is None or plan.business_id != business.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Plan not found")

    session = retrieve_checkout_session(body.session_id)
    if not checkout_session_is_paid(session):
        raise HTTPException(
            status_code=status.HTTP_402_PAYMENT_REQUIRED,
            detail="Checkout session is not paid",
        )

    metadata = session.get("metadata") or {}
    if metadata.get("fbx_checkout_kind") != "business_plan":
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Not a business plan checkout session",
        )
    if metadata.get("fbx_business_id") != str(business.id):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Checkout session does not belong to this business",
        )
    if metadata.get("fbx_plan_id") != str(plan.id):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Checkout session plan mismatch",
        )
    owner_id = metadata.get("fbx_user_id")
    if owner_id and owner_id != user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Checkout session does not belong to current user",
        )
    if not owner_id:
        session = {**session, "metadata": {**metadata, "fbx_user_id": user.id}}

    apply_checkout_session_completed(db, session)
    membership = db.scalar(
        select(BusinessMembership)
        .where(
            BusinessMembership.business_id == business.id,
            BusinessMembership.member_user_id == user.id,
            BusinessMembership.plan_id == plan.id,
        )
        .order_by(BusinessMembership.created_at.desc())
    )
    if membership is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Membership not created — retry or contact support",
        )
    return PlanCheckoutConfirmResponse(
        membership_id=membership.id,
        status=membership.status,
    )


# --- Join requests ---


@router.get("/{business_id}/requests", response_model=PaginatedResponse)
def list_requests(
    business_id: uuid.UUID,
    business: Business = Depends(get_owned_business),
    db: Session = Depends(get_db),
    limit: int = Query(50, ge=1, le=100),
    offset: int = Query(0, ge=0),
) -> PaginatedResponse:
    stmt = select(BusinessJoinRequest).where(
        BusinessJoinRequest.business_id == business.id,
        BusinessJoinRequest.status == JoinRequestStatus.pending,
    )
    total = (
        db.scalar(
            select(func.count())
            .select_from(BusinessJoinRequest)
            .where(
                BusinessJoinRequest.business_id == business.id,
                BusinessJoinRequest.status == JoinRequestStatus.pending,
            )
        )
        or 0
    )
    rows = db.scalars(stmt.order_by(BusinessJoinRequest.created_at.desc()).limit(limit).offset(offset)).all()
    items = [
        JoinRequestResponse(
            id=r.id,
            business_id=r.business_id,
            user_id=r.user_id,
            status=r.status,
            created_at=r.created_at,
        )
        for r in rows
    ]
    return PaginatedResponse(items=items, total=total, limit=limit, offset=offset)


@router.post("/{business_id}/requests", response_model=JoinRequestResponse, status_code=status.HTTP_201_CREATED)
def create_request(
    business_id: uuid.UUID,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> JoinRequestResponse:
    business = get_business_or_404(db, business_id)
    assert_business_verified(business)
    if business.owner_id == user.id:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Cannot request own business")

    existing = get_pending_join_request(db, business.id, user.id)
    if existing:
        return JoinRequestResponse(
            id=existing.id,
            business_id=existing.business_id,
            user_id=existing.user_id,
            status=existing.status,
            created_at=existing.created_at,
        )

    req = BusinessJoinRequest(business_id=business.id, user_id=user.id)
    db.add(req)
    db.commit()
    db.refresh(req)
    return JoinRequestResponse(
        id=req.id,
        business_id=req.business_id,
        user_id=req.user_id,
        status=req.status,
        created_at=req.created_at,
    )


@router.post("/{business_id}/requests/{request_user_id}/accept", response_model=MembershipResponse)
def accept_request(
    business_id: uuid.UUID,
    request_user_id: str,
    business: Business = Depends(get_owned_business),
    db: Session = Depends(get_db),
) -> MembershipResponse:
    req = get_pending_join_request(db, business.id, request_user_id)
    if req is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Pending request not found")
    req.status = JoinRequestStatus.accepted
    membership = BusinessMembership(
        business_id=business.id,
        member_user_id=request_user_id,
        status=MembershipStatus.active,
    )
    db.add(membership)
    db.commit()
    db.refresh(membership)
    return membership_to_response(db, membership)


@router.post("/{business_id}/requests/{request_user_id}/reject", status_code=status.HTTP_204_NO_CONTENT)
def reject_request(
    business_id: uuid.UUID,
    request_user_id: str,
    business: Business = Depends(get_owned_business),
    db: Session = Depends(get_db),
) -> None:
    req = get_pending_join_request(db, business.id, request_user_id)
    if req is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Pending request not found")
    req.status = JoinRequestStatus.rejected
    db.commit()


# --- Members ---


@router.get("/{business_id}/members", response_model=PaginatedResponse)
def list_members(
    business_id: uuid.UUID,
    business: Business = Depends(get_owned_business),
    db: Session = Depends(get_db),
    status_filter: str | None = Query(None, alias="status"),
    limit: int = Query(50, ge=1, le=100),
    offset: int = Query(0, ge=0),
) -> PaginatedResponse:
    stmt = select(BusinessMembership).where(BusinessMembership.business_id == business.id)
    if status_filter:
        try:
            stmt = stmt.where(BusinessMembership.status == MembershipStatus(status_filter))
        except ValueError:
            raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="Invalid status")
    count_stmt = select(func.count()).select_from(BusinessMembership).where(
        BusinessMembership.business_id == business.id
    )
    if status_filter:
        count_stmt = count_stmt.where(BusinessMembership.status == MembershipStatus(status_filter))
    total = db.scalar(count_stmt) or 0
    rows = db.scalars(stmt.order_by(BusinessMembership.created_at.desc()).limit(limit).offset(offset)).all()
    items = [membership_to_response(db, m) for m in rows]
    return PaginatedResponse(items=items, total=total, limit=limit, offset=offset)


@router.post("/{business_id}/members", response_model=MembershipResponse, status_code=status.HTTP_201_CREATED)
def add_member(
    business_id: uuid.UUID,
    body: MembershipCreate,
    business: Business = Depends(get_owned_business),
    db: Session = Depends(get_db),
) -> MembershipResponse:
    assert_business_verified(business)
    if not body.external_email and body.plan_id is None:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="external_email or plan_id required",
        )
    if body.plan_id:
        plan = db.get(BusinessSubscriptionPlan, body.plan_id)
        if plan is None or plan.business_id != business.id:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Plan not found")

    membership = BusinessMembership(
        business_id=business.id,
        plan_id=body.plan_id,
        external_email=body.external_email,
        status=MembershipStatus.pending if body.external_email else MembershipStatus.active,
    )
    db.add(membership)
    db.commit()
    db.refresh(membership)
    return membership_to_response(db, membership)


@router.delete("/{business_id}/members/{member_id}", status_code=status.HTTP_204_NO_CONTENT)
def remove_member(
    business_id: uuid.UUID,
    member_id: uuid.UUID,
    business: Business = Depends(get_owned_business),
    db: Session = Depends(get_db),
) -> None:
    membership = db.get(BusinessMembership, member_id)
    if membership is None or membership.business_id != business.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Membership not found")
    membership.status = MembershipStatus.canceled
    db.commit()


# --- Connect ---


@router.post("/{business_id}/connect/onboard", response_model=ConnectOnboardResponse)
def connect_onboard(
    business_id: uuid.UUID,
    business: Business = Depends(get_owned_business),
    db: Session = Depends(get_db),
) -> ConnectOnboardResponse:
    """Deprecated — use embedded wizard at POST /connect/init."""
    assert_business_verified(business)
    raise HTTPException(
        status_code=status.HTTP_410_GONE,
        detail="Hosted Connect onboarding is disabled. Use POST /connect/init and the in-app wizard.",
    )


@router.get("/{business_id}/connect/status", response_model=ConnectStatusResponse)
def connect_status(
    business_id: uuid.UUID,
    business: Business = Depends(get_owned_business),
    db: Session = Depends(get_db),
) -> ConnectStatusResponse:
    status = get_connect_account_status(
        business.stripe_connect_account_id,
        db_onboarding_complete=business.connect_onboarding_complete,
        onboarding_mode=business.connect_onboarding_mode,
    )
    if status.onboarding_complete != business.connect_onboarding_complete:
        business.connect_onboarding_complete = status.onboarding_complete
        db.commit()

    return ConnectStatusResponse(
        account_id=business.stripe_connect_account_id,
        onboarding_complete=status.onboarding_complete,
        charges_enabled=status.charges_enabled,
        payouts_enabled=status.payouts_enabled,
        requirements_due=status.requirements_due,
    )
