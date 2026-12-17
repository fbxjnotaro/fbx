from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from apps.fbx_api.deps import get_current_user
from apps.fbx_api.membership_helpers import membership_to_response
from apps.fbx_api.schemas import MembershipResponse, PaginatedResponse
from fbx_platform.database import get_db
from fbx_platform.models import BusinessMembership, User

router = APIRouter(prefix="/memberships", tags=["memberships"])


@router.get("/mine", response_model=PaginatedResponse)
def list_my_memberships(
    limit: int = Query(50, ge=1, le=100),
    offset: int = Query(0, ge=0),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> PaginatedResponse:
    stmt = select(BusinessMembership).where(BusinessMembership.member_user_id == user.id)
    total = (
        db.scalar(
            select(func.count())
            .select_from(BusinessMembership)
            .where(BusinessMembership.member_user_id == user.id)
        )
        or 0
    )
    rows = db.scalars(stmt.order_by(BusinessMembership.created_at.desc()).limit(limit).offset(offset)).all()
    items = [membership_to_response(db, m) for m in rows]
    return PaginatedResponse(items=items, total=total, limit=limit, offset=offset)
