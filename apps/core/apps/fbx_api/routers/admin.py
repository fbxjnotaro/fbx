from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status as http_status
from sqlalchemy import delete, or_, select
from sqlalchemy.orm import Session

from apps.fbx_api.deps import require_admin
from apps.fbx_api.routers.events import _event_to_response
from apps.fbx_api.schemas import (
    AdminAccountResponse,
    AdminBusinessResponse,
    AdminEventResponse,
    AdminMediaDecision,
    AdminMediaResponse,
    AdminModerationResponse,
    AdminReportResponse,
)
from fbx_platform.database import get_db
from fbx_platform.models import (
    Business,
    Event,
    EventMedia,
    EventReport,
    EventSource,
    EventStatus,
    User,
    UserRole,
    UserStatus,
)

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


@router.get("/moderation", response_model=AdminModerationResponse)
def list_moderation(
    _admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> AdminModerationResponse:
    """Every photo link, newest first, and the reports nobody settled yet, oldest first."""
    media = db.execute(
        select(EventMedia, Event.name, User.email)
        .join(Event, Event.id == EventMedia.event_id)
        .join(User, User.id == Event.owner_id)
        .order_by(EventMedia.created_at.desc())
    ).all()
    reports = db.execute(
        select(EventReport, Event.name)
        .join(Event, Event.id == EventReport.event_id)
        .order_by(EventReport.created_at)
    ).all()
    return AdminModerationResponse(
        media=[
            AdminMediaResponse(
                id=row.id,
                event_id=row.event_id,
                event_name=event_name,
                owner_email=owner_email,
                platform=row.platform,
                url=row.url,
                embed_url=row.embed_url,
                status=row.status,
            )
            for row, event_name, owner_email in media
        ],
        reports=[
            AdminReportResponse(
                id=row.id,
                event_id=row.event_id,
                event_name=event_name,
                reason=row.reason,
                message=row.message,
                created_at=row.created_at,
            )
            for row, event_name in reports
        ],
    )


@router.post("/media/{media_id}", status_code=http_status.HTTP_204_NO_CONTENT)
def decide_media(
    media_id: UUID,
    body: AdminMediaDecision,
    _admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> None:
    media = db.get(EventMedia, media_id)
    if media is None:
        raise HTTPException(http_status.HTTP_404_NOT_FOUND, detail="Link not found")
    media.status = body.status
    db.commit()


@router.delete("/reports/{report_id}", status_code=http_status.HTTP_204_NO_CONTENT)
def settle_report(
    report_id: UUID,
    _admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> None:
    db.execute(delete(EventReport).where(EventReport.id == report_id))
    db.commit()
