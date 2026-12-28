import uuid
from dataclasses import dataclass

from fastapi import Depends, HTTPException, Request, status
from sqlalchemy.orm import Session

from fbx_platform import second_factor
from fbx_platform.auth import resolve_session, upsert_test_user
from fbx_platform.config import get_settings
from fbx_platform.database import get_db
from fbx_platform.models import Business, User, UserRole, UserSession
from fbx_platform.subscription_service import assert_business_owner, get_business_or_404


@dataclass
class Authenticated:
    session: UserSession
    user: User


def optional_session(request: Request, db: Session = Depends(get_db)) -> Authenticated | None:
    token = request.cookies.get(get_settings().session_cookie_name)
    if not token:
        return None
    resolved = resolve_session(db, token)
    return Authenticated(*resolved) if resolved else None


def require_session(auth: Authenticated | None = Depends(optional_session)) -> Authenticated:
    if auth is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="not_authenticated")
    return auth


def require_second_factor(current: Authenticated = Depends(require_session)) -> Authenticated:
    """Only a cookie session can carry a second factor, so X-Test-Uid never passes here."""
    if not second_factor.is_fresh(current.session):
        raise HTTPException(status.HTTP_403_FORBIDDEN, detail="second_factor_required")
    return current


def get_optional_user(
    request: Request,
    db: Session = Depends(get_db),
    auth: Authenticated | None = Depends(optional_session),
) -> User | None:
    if auth is not None:
        return auth.user
    test_uid = request.headers.get("X-Test-Uid")
    if test_uid and get_settings().auth_allow_test_header:
        return upsert_test_user(
            db,
            test_uid,
            email=request.headers.get("X-Test-Email"),
            display_name=request.headers.get("X-Test-Name", "Test User"),
        )
    return None


def get_current_user(user: User | None = Depends(get_optional_user)) -> User:
    if user is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="not_authenticated")
    return user


def require_partner(user: User = Depends(get_current_user)) -> User:
    if user.role != UserRole.partner:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Partner role required",
        )
    return user


def require_admin(user: User = Depends(get_current_user)) -> User:
    if user.role != UserRole.admin:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin role required",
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
