import math
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import or_, select, func
from sqlalchemy.orm import Session

from apps.fbx_api.deps import get_current_user, require_partner
from apps.fbx_api.schemas import (
    EventCreate,
    EventGeoSearchResponse,
    EventGeoSearchResult,
    EventResponse,
    EventUpdate,
)
from fbx_platform.database import get_db
from fbx_platform.models import Event, User

router = APIRouter(prefix="/events", tags=["events"])


def _haversine_distance(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Calculate distance in kilometers between two points using haversine formula."""
    R = 6371  # Earth's radius in kilometers

    lat1_rad = math.radians(lat1)
    lat2_rad = math.radians(lat2)
    delta_lat = math.radians(lat2 - lat1)
    delta_lon = math.radians(lon2 - lon1)

    a = (
        math.sin(delta_lat / 2) ** 2
        + math.cos(lat1_rad) * math.cos(lat2_rad) * math.sin(delta_lon / 2) ** 2
    )
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))

    return R * c


def _event_to_response(event: Event) -> EventResponse:
    return EventResponse(
        id=event.id,
        owner_id=event.owner_id,
        name=event.name,
        description=event.description,
        location=event.location,
        latitude=float(event.latitude) if event.latitude is not None else None,
        longitude=float(event.longitude) if event.longitude is not None else None,
        starts_at=event.starts_at,
        ends_at=event.ends_at,
        is_all_day=event.is_all_day,
        is_public=event.is_public,
        price=float(event.price),
        member_limit=event.member_limit,
        color=event.color,
        recurrence_rule=event.recurrence_rule,
        created_at=event.created_at,
        updated_at=event.updated_at,
    )


@router.get("", response_model=list[EventResponse])
def list_events(
    mine: bool = Query(False),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[EventResponse]:
    stmt = select(Event)
    if mine:
        stmt = stmt.where(Event.owner_id == user.id)
    else:
        stmt = stmt.where(or_(Event.is_public.is_(True), Event.owner_id == user.id))
    stmt = stmt.order_by(Event.starts_at.asc())
    events = db.scalars(stmt).all()
    return [_event_to_response(e) for e in events]


@router.get("/search", response_model=EventGeoSearchResult)
def search_events_by_location(
    lat: float = Query(..., ge=-90, le=90, description="Latitude"),
    lng: float = Query(..., ge=-180, le=180, description="Longitude"),
    radius: float = Query(..., ge=1, le=10, description="Search radius in km"),
    tags: str | None = Query(None, description="Comma-separated list of tags to filter"),
    limit: int = Query(100, ge=1, le=100, description="Maximum number of results"),
    offset: int = Query(0, ge=0, description="Offset for pagination"),
    db: Session = Depends(get_db),
) -> EventGeoSearchResult:
    """
    Search for public events within a geographic radius.
    
    This endpoint is public and does not require authentication.
    """
    # Query all public events with coordinates
    stmt = select(Event).where(
        Event.is_public.is_(True),
        Event.latitude.isnot(None),
        Event.longitude.isnot(None),
    )
    
    all_events = db.scalars(stmt).all()
    
    # Filter by distance using haversine
    nearby_events = []
    for event in all_events:
        if event.latitude is None or event.longitude is None:
            continue
        distance = _haversine_distance(lat, lng, float(event.latitude), float(event.longitude))
        if distance <= radius:
            nearby_events.append(event)
    
    # TODO: Filter by tags when tag system is implemented
    # For now, we'll ignore the tags parameter
    
    total = len(nearby_events)
    
    # Apply pagination
    paginated_events = nearby_events[offset : offset + limit]
    
    # Convert to response format
    events_response = []
    for event in paginated_events:
        owner = db.get(User, event.owner_id)
        events_response.append(
            EventGeoSearchResponse(
                id=f"evt_{str(event.id).replace('-', '')[:10]}",
                title=event.name,
                description=event.description,
                latitude=float(event.latitude),
                longitude=float(event.longitude),
                start_time=event.starts_at.isoformat(),
                end_time=event.ends_at.isoformat(),
                tags=[],  # TODO: Implement tags system
                venue=event.location,
                host={
                    "id": owner.id if owner else event.owner_id,
                    "name": owner.display_name if owner and owner.display_name else "Unknown",
                    "avatarUrl": owner.photo_url if owner and owner.photo_url else None,
                },
                attendees_count=0,  # TODO: Implement attendees tracking
                max_capacity=event.member_limit,
            )
        )
    
    return EventGeoSearchResult(
        events=events_response,
        total=total,
        has_more=(offset + limit) < total,
    )


@router.get("/{event_id}", response_model=EventResponse)
def get_event(
    event_id: UUID,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> EventResponse:
    event = db.get(Event, event_id)
    if event is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Event not found")
    if not event.is_public and event.owner_id != user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not allowed")
    return _event_to_response(event)


@router.post("", response_model=EventResponse, status_code=status.HTTP_201_CREATED)
def create_event(
    body: EventCreate,
    user: User = Depends(require_partner),
    db: Session = Depends(get_db),
) -> EventResponse:
    if body.ends_at <= body.starts_at:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="ends_at must be after starts_at",
        )
    event = Event(
        owner_id=user.id,
        name=body.name,
        description=body.description,
        location=body.location,
        latitude=body.latitude,
        longitude=body.longitude,
        starts_at=body.starts_at,
        ends_at=body.ends_at,
        is_all_day=body.is_all_day,
        is_public=body.is_public,
        price=body.price,
        member_limit=body.member_limit,
        color=body.color,
        recurrence_rule=body.recurrence_rule,
    )
    db.add(event)
    db.commit()
    db.refresh(event)
    return _event_to_response(event)


@router.patch("/{event_id}", response_model=EventResponse)
def update_event(
    event_id: UUID,
    body: EventUpdate,
    user: User = Depends(require_partner),
    db: Session = Depends(get_db),
) -> EventResponse:
    event = db.get(Event, event_id)
    if event is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Event not found")
    if event.owner_id != user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not owner")

    data = body.model_dump(exclude_unset=True)
    if "starts_at" in data or "ends_at" in data:
        starts = data.get("starts_at", event.starts_at)
        ends = data.get("ends_at", event.ends_at)
        if ends <= starts:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="ends_at must be after starts_at",
            )

    for key, value in data.items():
        setattr(event, key, value)

    db.commit()
    db.refresh(event)
    return _event_to_response(event)


@router.delete("/{event_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_event(
    event_id: UUID,
    user: User = Depends(require_partner),
    db: Session = Depends(get_db),
) -> None:
    event = db.get(Event, event_id)
    if event is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Event not found")
    if event.owner_id != user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not owner")
    db.delete(event)
    db.commit()
