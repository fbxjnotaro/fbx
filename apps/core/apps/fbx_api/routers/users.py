from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from apps.fbx_api.deps import get_current_user
from apps.fbx_api.schemas import (
    PlatformSubscriptionSummary,
    UserMeResponse,
    UserMeUpdate,
    UserProfileResponse,
)
from fbx_platform.database import get_db
from fbx_platform.geocode import geocode_place
from fbx_platform.locales import is_supported_locale, resolve_locale
from fbx_platform.models import User, UserProfile
from fbx_platform.plus import OFFER_FLAGS, sees_offers
from fbx_platform.subscription_service import count_owned_businesses, get_active_platform_subscription

router = APIRouter(prefix="/users", tags=["users"])


def _coordinate(value) -> float | None:
    return float(value) if value is not None else None


def _user_to_response(user: User, db: Session) -> UserMeResponse:
    profile = user.profile
    interests = (profile.interests or []) if profile else []
    if not sees_offers(db, user):
        interests = [interest for interest in interests if interest not in OFFER_FLAGS]
    platform_sub = get_active_platform_subscription(db, user.id)
    platform_summary = None
    if platform_sub:
        platform_summary = PlatformSubscriptionSummary(
            kind=platform_sub.kind,
            status=platform_sub.status,
            current_period_end=platform_sub.current_period_end,
        )
    return UserMeResponse(
        id=user.id,
        email=user.email,
        display_name=user.display_name,
        photo_url=user.photo_url,
        role=user.role,
        preferred_locale=user.preferred_locale,
        profile=UserProfileResponse(
            interests=interests,
            location=profile.location,
            location_latitude=_coordinate(profile.location_latitude),
            location_longitude=_coordinate(profile.location_longitude),
            capabilities=profile.capabilities,
        )
        if profile
        else UserProfileResponse(),
        platform_subscription=platform_summary,
        owned_businesses_count=count_owned_businesses(db, user.id),
    )


@router.get("/me", response_model=UserMeResponse)
def get_me(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> UserMeResponse:
    db.refresh(user, attribute_names=["profile"])
    return _user_to_response(user, db)


@router.patch("/me", response_model=UserMeResponse)
def update_me(
    body: UserMeUpdate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> UserMeResponse:
    if set(OFFER_FLAGS).intersection(body.interests or []) and not sees_offers(db, user):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="plus_required")

    address = body.location.strip() if body.location is not None else None
    coordinates = None
    if address:
        coordinates = geocode_place(address, locale=user.preferred_locale)
        if coordinates is None:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                detail="Could not resolve this address to map coordinates",
            )

    if body.display_name is not None:
        user.display_name = body.display_name

    if body.preferred_locale is not None:
        if body.preferred_locale == "":
            user.preferred_locale = None
        elif not is_supported_locale(body.preferred_locale):
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="Unsupported preferred_locale",
            )
        else:
            user.preferred_locale = resolve_locale(body.preferred_locale)

    profile = db.get(UserProfile, user.id)
    if profile is None:
        profile = UserProfile(user_id=user.id, interests=[], capabilities={})
        db.add(profile)

    if body.interests is not None:
        profile.interests = list(dict.fromkeys(body.interests))
    if address is not None:
        profile.location = address or None
        profile.location_latitude, profile.location_longitude = coordinates or (None, None)
    if body.capabilities is not None:
        profile.capabilities = body.capabilities

    db.commit()
    db.refresh(user, attribute_names=["profile"])
    return _user_to_response(user, db)
