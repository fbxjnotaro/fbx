import uuid

from fastapi import Depends, HTTPException, Request, status
from sqlalchemy.orm import Session

from fbx_platform.auth import get_auth_user_from_request, upsert_user_from_auth
from fbx_platform.database import get_db
from fbx_platform.models import Business, User, UserRole
from fbx_platform.subscription_service import assert_business_owner, get_business_or_404


def get_current_user(request: Request, db: Session = Depends(get_db)) -> User:
    auth_user = get_auth_user_from_request(request)
    return upsert_user_from_auth(db, auth_user)


def require_partner(user: User = Depends(get_current_user)) -> User:
    if user.role != UserRole.partner:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Partner role required",
        )
    return user


def get_owned_business(
    business_id: uuid.UUID,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Business:
    business = get_business_or_404(db, business_id)
    assert_business_owner(business, user)
    return business
