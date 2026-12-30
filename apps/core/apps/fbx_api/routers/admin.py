from fastapi import APIRouter, Depends, Query
from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from apps.fbx_api.deps import require_admin
from apps.fbx_api.routers.events import _event_to_response
from apps.fbx_api.schemas import AdminAccountResponse, AdminBusinessResponse, AdminEventResponse
from fbx_platform.database import get_db
from fbx_platform.models import Business, Event, EventSource, EventStatus, User, UserRole, UserStatus

router = APIRouter(prefix="/admin", tags=["admin"])


def _account(user: User) -> AdminAccountResponse:
    return AdminAccountResponse(
        id=user.id,
        email=user.email,
        display_name=user.display_name,
        role=user.role,
        status=user.status.value,
        email_verified=user.email_verified_at is not None,
    )


def _admin_event(event: Event, owner: User | None) -> AdminEventResponse:
    payload = _event_to_response(event, sees_offer=True).model_dump()
    payload["owner_email"] = owner.email if owner else None
    return AdminEventResponse.model_validate(payload)


@router.get("/events", response_model=list[AdminEventResponse])
def list_admin_events(
    source: EventSource | None = Query(None),
    status: EventStatus | None = Query(None),
    q: str | None = Query(None, max_length=200),
    _admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> list[AdminEventResponse]:
    stmt = select(Event)
    if source is not None:
        stmt = stmt.where(Event.source == source)
    if status is not None:
        stmt = stmt.where(Event.status == status)
    text = (q or "").strip()
    if text:
        pattern = f"%{text}%"
        stmt = stmt.where(or_(Event.name.ilike(pattern), Event.location.ilike(pattern)))
    events = db.scalars(stmt.order_by(Event.starts_at.asc())).all()
    owners = {
        user.id: user
        for user in db.scalars(select(User).where(User.id.in_({event.owner_id for event in events}))).all()
    } if events else {}
    return [_admin_event(event, owners.get(event.owner_id)) for event in events]


@router.get("/users", response_model=list[AdminAccountResponse])
def list_admin_users(
    q: str | None = Query(None, max_length=200),
    _admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> list[AdminAccountResponse]:
    stmt = select(User).where(User.status != UserStatus.deleted)
    text = (q or "").strip()
    if text:
        pattern = f"%{text}%"
        stmt = stmt.where(or_(User.email.ilike(pattern), User.display_name.ilike(pattern)))
    users = db.scalars(stmt.order_by(User.email.asc())).all()
    return [_account(user) for user in users]


@router.get("/team", response_model=list[AdminAccountResponse])
def list_admin_team(
    _admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> list[AdminAccountResponse]:
    users = db.scalars(select(User).where(User.role == UserRole.admin).order_by(User.email.asc())).all()
    return [_account(user) for user in users]


@router.get("/businesses", response_model=list[AdminBusinessResponse])
def list_admin_businesses(
    _admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> list[AdminBusinessResponse]:
    businesses = db.scalars(select(Business).order_by(Business.title.asc())).all()
    owners = {
        user.id: user
        for user in db.scalars(
            select(User).where(User.id.in_({business.owner_id for business in businesses}))
        ).all()
    } if businesses else {}
    return [
        AdminBusinessResponse(
            id=business.id,
            title=business.title,
            email=business.email,
            owner_id=business.owner_id,
            owner_email=owners[business.owner_id].email if business.owner_id in owners else None,
            is_verified=business.is_verified,
        )
        for business in businesses
    ]
