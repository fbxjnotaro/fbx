import json
from typing import Any, Literal
from uuid import UUID

from fastapi import (
    APIRouter,
    BackgroundTasks,
    Body,
    Depends,
    HTTPException,
    Query,
    Request,
    Response,
    status,
)
from fastapi.responses import JSONResponse
from sqlalchemy import and_, func, or_, select
from sqlalchemy.orm import Session
from starlette.datastructures import UploadFile

from apps.fbx_api.deps import get_current_user, get_optional_user, require_admin
from apps.fbx_api.middleware import client_ip
from apps.fbx_api.schemas import (
    EventBulkDelete,
    EventBulkDeleteResult,
    EventBulkResult,
    EventBulkRow,
    EventErrorsResponse,
    EventGeoSearchResponse,
    EventGeoSearchResult,
    EventPageResponse,
    EventReportRequest,
    EventResponse,
    EventTickets,
    EventTranslationResponse,
    OwnMediaResponse,
    PublicMedia,
)
from fbx_platform.database import get_db
from fbx_platform.distance import distance_km
from fbx_platform.event_expiry import (
    as_utc,
    event_has_ended,
    event_has_page,
    event_is_on_map,
    still_on_map_clause,
    utc_now,
)
from fbx_platform.event_files import MAX_ROWS, SheetRow, read_event_file, template_csv, template_xlsx
from fbx_platform.event_input import (
    EventInput,
    EventInputError,
    RowError,
    apply_input,
    input_from_event,
    merge_patch,
    parse_event,
    settle_imported_offer,
)
from fbx_platform.event_media import set_media
from fbx_platform.geocode import both_coordinates_blank, geocode_place, location_text
from fbx_platform.models import (
    Event,
    EventReport,
    EventSource,
    EventStatus,
    MediaStatus,
    User,
    UserRole,
)
from fbx_platform.moderation_mail import (
    admin_addresses,
    new_links_email,
    report_email,
    send_to_admins,
)
from fbx_platform.plus import OFFER_FLAGS, offer_visible, sees_offers, visible_tags
from fbx_platform.rate_limit import check_rate_limit
from fbx_platform.ticket_orders import (
    check_new_end,
    event_has_orders,
    events_with_places,
    search_ticket,
)
from fbx_platform.ticket_sales import check_tickets, set_tickets, visitor_price_cents

router = APIRouter(prefix="/events", tags=["events"])

_INPUT_ERRORS: dict[int | str, dict[str, Any]] = {422: {"model": EventErrorsResponse}}
_PIN_REQUIRED = "Required to publish a public event on the map"
REPORTS_PER_HOUR = 10
# More say nothing new, and nobody can fill the Admin's list with one event.
MAX_OPEN_REPORTS = 20
# Beyond this the links still show in the admin area, without an e-mail.
LINK_MAILS_PER_HOUR = 10
_LOOKUP_FAILED = "Could not resolve this address to map coordinates"


def _event_to_response(event: Event, sees_offer: bool) -> EventResponse:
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
        price=float(event.price) if event.price is not None else None,
        member_limit=event.member_limit,
        color=event.color,
        recurrence_rule=event.recurrence_rule,
        external_id=event.external_id,
        business_id=event.business_id,
        timezone=event.timezone,
        price_cents=event.price_cents,
        currency=event.currency,
        tags=visible_tags(event, sees_offer),
        free_entry=event.free_entry,
        free_food=event.free_food if sees_offer else None,
        free_drink=event.free_drink if sees_offer else None,
        free_offer=event.free_offer if sees_offer else None,
        kind=event.kind,
        source=event.source,
        source_name=event.source_name,
        source_url=event.source_url,
        organizer_email=event.organizer_email,
        status=event.status,
        active=event.status == EventStatus.published,
        on_map=event_is_on_map(event),
        has_page=event_has_page(event),
        source_locale=event.source_locale,
        listing_credits_spent=event.listing_credits_spent,
        commission_bps=event.commission_bps,
        ticket_mode=event.ticket_mode,
        translations={
            t.locale: EventTranslationResponse(
                title=t.title,
                description=t.description,
                translation_status=t.translation_status,
            )
            for t in event.translations
        },
        created_at=event.created_at,
        updated_at=event.updated_at,
    )


def _search_tags(event: Event, sees_offer: bool) -> list[str]:
    kind = [event.kind.value] if event.kind else []
    flags = ("free_entry", *OFFER_FLAGS) if sees_offer else ("free_entry",)
    stated = [flag for flag in flags if getattr(event, flag)]
    return list(dict.fromkeys([*kind, *stated, *visible_tags(event, sees_offer)]))


def _search_fields(db: Session, event: Event, user: User | None, sees_all: bool) -> dict[str, Any]:
    owner = db.get(User, event.owner_id)
    sees_offer = offer_visible(event, user, sees_all)
    return {
        "id": f"evt_{str(event.id).replace('-', '')[:10]}",
        "page_id": event.id,
        "timezone": event.timezone,
        "is_all_day": event.is_all_day,
        "title": event.name,
        "description": event.description,
        "latitude": float(event.latitude),
        "longitude": float(event.longitude),
        "start_time": as_utc(event.starts_at).isoformat(),
        "end_time": as_utc(event.ends_at).isoformat(),
        "tags": _search_tags(event, sees_offer),
        "venue": event.location,
        "price_cents": visitor_price_cents(event),
        "currency": event.currency,
        "source_name": event.source_name,
        "source_url": event.source_url,
        "host": {
            "id": owner.id if owner else event.owner_id,
            "name": owner.display_name if owner and owner.display_name else "Unknown",
            "avatarUrl": owner.photo_url if owner and owner.photo_url else None,
        },
        "free_offer": event.free_offer if sees_offer else None,
        "attendees_count": 0,
        "max_capacity": event.member_limit,
        "added_by_admin": event.source != EventSource.user
        or (owner is not None and owner.role == UserRole.admin),
        "ticket": search_ticket(db, event),
    }


def _with_media(event: Event, sees_offer: bool) -> EventResponse:
    """For who can edit the event: also the links and how it sells."""
    response = _event_to_response(event, sees_offer)
    if event.ticket_mode is not None:
        response.tickets = EventTickets(
            mode=event.ticket_mode,
            url=event.ticket_url,
            commission_bps=event.ticket_commission_bps,
            fee_on_top=event.ticket_fee_on_top,
        )
    response.media = [OwnMediaResponse.model_validate(media) for media in event.media]
    return response


def _public_event(db: Session, event_id: UUID) -> Event:
    event = db.get(Event, event_id)
    if event is None or not event_has_page(event):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Event not found")
    return event


def _visible_to(user: User):
    return or_(
        and_(Event.is_public.is_(True), Event.status == EventStatus.published),
        Event.owner_id == user.id,
    )


def _can_manage(event: Event, user: User) -> bool:
    return event.owner_id == user.id or user.role == UserRole.admin


def _owned_event(db: Session, event_id: UUID, user: User) -> Event:
    event = db.get(Event, event_id)
    if event is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Event not found")
    if not _can_manage(event, user):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not owner")
    return event


def _fill_pin(values: dict[str, Any]) -> bool:
    """Look `location` up when no coordinates came. True when the address was not found."""
    query = location_text(values)
    if not query or not both_coordinates_blank(values):
        return False
    found = geocode_place(query, locale=str(values.get("source_locale") or "en"))
    if found:
        values["latitude"], values["longitude"] = found
    return found is None


def _lookup_errors(errors: list[RowError], row: int | None) -> list[RowError]:
    """Name the address as the problem, not the two coordinates nobody typed."""
    if not any(error.message == _PIN_REQUIRED for error in errors):
        return errors
    others = [error for error in errors if error.message != _PIN_REQUIRED]
    return [*others, RowError(row=row, field="location", message=_LOOKUP_FAILED)]


def _parse_with_pin(values: dict[str, Any], may_draft: bool) -> EventInput:
    """With `may_draft`, an event whose address is not found is kept as a draft."""
    lookup_failed = _fill_pin(values)
    try:
        return parse_event(values)
    except EventInputError as exc:
        if not lookup_failed:
            raise
        only_pin = all(error.message == _PIN_REQUIRED for error in exc.errors)
        if may_draft and only_pin:
            values.pop("active", None)
            return parse_event({**values, "status": EventStatus.draft})
        raise EventInputError(_lookup_errors(exc.errors, None)) from None


def _assert_external_id_free(
    db: Session, owner_id: str, data: EventInput, event_id: UUID | None = None
) -> None:
    if data.external_id is None:
        return
    taken = db.scalar(
        select(Event.id).where(
            Event.owner_id == owner_id, Event.external_id == data.external_id
        )
    )
    if taken is not None and taken != event_id:
        raise EventInputError(
            [RowError(row=None, field="external_id", message="You already have an event with this external_id")]
        )


@router.get("", response_model=list[EventResponse])
def list_events(
    mine: bool = Query(False),
    all_owners: bool = Query(False, alias="all"),
    source: EventSource | None = Query(None),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[EventResponse]:
    stmt = select(Event)
    if all_owners:
        if user.role != UserRole.admin:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Admin role required")
        if source is not None:
            stmt = stmt.where(Event.source == source)
    elif mine:
        stmt = stmt.where(Event.owner_id == user.id)
        if source is not None:
            stmt = stmt.where(Event.source == source)
    else:
        stmt = stmt.where(_visible_to(user))
        if source is not None:
            stmt = stmt.where(Event.source == source)
    stmt = stmt.order_by(Event.starts_at.asc())
    events = db.scalars(stmt).all()
    sees_all = sees_offers(db, user)
    answers = [_event_to_response(e, offer_visible(e, user, sees_all)) for e in events]
    if mine and not all_owners:
        taken = events_with_places(db, user.id)
        for answer in answers:
            answer.has_sales = answer.ticket_mode is not None or answer.id in taken
    return answers


@router.get("/search", response_model=EventGeoSearchResult)
def search_events_by_location(
    lat: float = Query(..., ge=-90, le=90, description="Latitude"),
    lng: float = Query(..., ge=-180, le=180, description="Longitude"),
    radius: float = Query(..., ge=1, le=100, description="Search radius in km"),
    tags: str | None = Query(None, description="Comma-separated tags; an event matches when it has any of them"),
    limit: int = Query(100, ge=1, le=100, description="Maximum number of results"),
    offset: int = Query(0, ge=0, description="Offset for pagination"),
    user: User | None = Depends(get_optional_user),
    db: Session = Depends(get_db),
) -> EventGeoSearchResult:
    """
    Search for published public events within a geographic radius.
    
    This endpoint is public. Which events have free food or drink is only for fbx Plus, the
    event owner and the Admin: for anyone else `tags` never matches or shows it.
    """
    sees_all = sees_offers(db, user)
    now = utc_now()
    stmt = select(Event).where(
        Event.status == EventStatus.published,
        Event.is_public.is_(True),
        Event.latitude.isnot(None),
        Event.longitude.isnot(None),
        still_on_map_clause(now),
    )
    
    wanted = {tag.strip().lower() for tag in (tags or "").split(",") if tag.strip()}
    all_events = db.scalars(stmt).all()
    nearby_events: list[tuple[float, Event]] = []
    for event in all_events:
        if event.latitude is None or event.longitude is None:
            continue
        if event_has_ended(event, now):
            continue
        event_tags = _search_tags(event, offer_visible(event, user, sees_all))
        if wanted and not wanted.intersection(tag.lower() for tag in event_tags):
            continue
        distance = distance_km(lat, lng, float(event.latitude), float(event.longitude))
        if distance <= radius:
            nearby_events.append((distance, event))
    nearby_events.sort(key=lambda item: (item[0], item[1].starts_at, str(item[1].id)))
    total = len(nearby_events)
    paginated_events = [event for _, event in nearby_events[offset : offset + limit]]
    events_response = []
    for event in paginated_events:
        events_response.append(EventGeoSearchResponse(**_search_fields(db, event, user, sees_all)))

    return EventGeoSearchResult(
        events=events_response,
        total=total,
        has_more=(offset + limit) < total,
    )


@router.get("/template")
def download_event_template(format: Literal["csv", "xlsx"] = Query("csv")) -> Response:
    if format == "xlsx":
        content = template_xlsx()
        media_type = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    else:
        content = template_csv()
        media_type = "text/csv; charset=utf-8"
    return Response(
        content=content,
        media_type=media_type,
        headers={"Content-Disposition": f'attachment; filename="fbx-events-template.{format}"'},
    )


async def _bulk_rows(request: Request) -> list[SheetRow]:
    if request.headers.get("content-type", "").startswith("multipart/form-data"):
        upload = (await request.form()).get("file")
        if not isinstance(upload, UploadFile):
            raise EventInputError([RowError(row=None, field="file", message="Attach a .csv or .xlsx file")])
        return read_event_file(upload.filename or "", await upload.read())

    try:
        body = await request.json()
    except json.JSONDecodeError:
        body = None
    events = body.get("events") if isinstance(body, dict) else None
    if not isinstance(events, list) or not events:
        raise EventInputError(
            [RowError(row=None, field="events", message='Send {"events": [...]} or a multipart file')]
        )
    if len(events) > MAX_ROWS:
        raise EventInputError(
            [RowError(row=None, field="events", message=f"Import at most {MAX_ROWS} events at once")]
        )
    return [
        SheetRow(sheet_row=index, values=row if isinstance(row, dict) else {})
        for index, row in enumerate(events, start=1)
    ]


def _bulk_source(
    source: EventSource = Query(EventSource.user, description="Admin only unless `user`"),
    user: User = Depends(get_current_user),
) -> EventSource:
    if source != EventSource.user and user.role != UserRole.admin:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Admin role required")
    return source


@router.post(
    "/bulk",
    response_model=EventBulkResult,
    responses={422: {"model": EventBulkResult}},
)
def bulk_upsert_events(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    source: EventSource = Depends(_bulk_source),
    rows: list[SheetRow] = Depends(_bulk_rows),
    dry_run: bool = Query(False, description="Validate and preview without writing"),
) -> EventBulkResult | JSONResponse:
    """
    Create events from JSON `{"events": [...]}` or a multipart `file` (.csv / .xlsx with the
    template columns). Rows whose `external_id` you already used update that event.
    Every written row gets `source`. Any row error writes nothing.
    """
    errors: list[RowError] = []
    valid: list[tuple[int, EventInput]] = []
    row_of_external_id: dict[str, int] = {}
    for sheet_row in rows:
        values = dict(sheet_row.values)
        lookup_failed = _fill_pin(values)
        try:
            data = parse_event(values, sheet_row.sheet_row)
            if source != EventSource.user:
                data = settle_imported_offer(data, sheet_row.sheet_row)
        except EventInputError as exc:
            errors.extend(
                _lookup_errors(exc.errors, sheet_row.sheet_row) if lookup_failed else exc.errors
            )
            continue

        if data.external_id in row_of_external_id:
            errors.append(
                RowError(
                    row=sheet_row.sheet_row,
                    field="external_id",
                    message=f"Same external_id as row {row_of_external_id[data.external_id]}",
                )
            )
            continue
        if data.external_id:
            row_of_external_id[data.external_id] = sheet_row.sheet_row
        valid.append((sheet_row.sheet_row, data))

    existing = {
        event.external_id: event
        for event in db.scalars(
            select(Event).where(
                Event.owner_id == user.id,
                Event.external_id.in_(list(row_of_external_id)),
            )
        )
    }
    result = EventBulkResult(
        rows=[
            EventBulkRow(
                row=row,
                external_id=data.external_id,
                title=data.title,
                starts_at=data.from_datetime,
                status=data.status,
                action="update" if data.external_id in existing else "create",
            )
            for row, data in valid
        ],
        errors=errors,
    )
    if dry_run:
        return result
    if errors:
        return JSONResponse(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            content=result.model_dump(mode="json"),
        )

    created: list[Event] = []
    updated: list[Event] = []
    for _, data in valid:
        event = existing.get(data.external_id)
        if event is None:
            event = Event(owner_id=user.id)
            db.add(event)
            created.append(event)
        else:
            updated.append(event)
        apply_input(event, data)
        event.source = source
    db.commit()
    result.created = [_event_to_response(e, sees_offer=True) for e in created]
    result.updated = [_event_to_response(e, sees_offer=True) for e in updated]
    return result


@router.post("/bulk-delete", response_model=EventBulkDeleteResult)
def bulk_delete_events(
    body: EventBulkDelete,
    user: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> EventBulkDeleteResult:
    events = db.scalars(select(Event).where(Event.id.in_(body.ids))).all()
    for event in events:
        if event_has_orders(db, event.id):
            raise HTTPException(status.HTTP_409_CONFLICT, detail="event_has_orders")
        db.delete(event)
    db.commit()
    return EventBulkDeleteResult(deleted=len(events))


@router.get("/{event_id}", response_model=EventResponse)
def get_event(
    event_id: UUID,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> EventResponse:
    event = db.get(Event, event_id)
    if event is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Event not found")
    if not _can_manage(event, user) and not (
        event.is_public and event.status == EventStatus.published
    ):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not allowed")
    sees_offer = offer_visible(event, user, sees_offers(db, user))
    if _can_manage(event, user):
        return _with_media(event, sees_offer)
    return _event_to_response(event, sees_offer)


@router.get("/{event_id}/page", response_model=EventPageResponse)
def get_event_page(
    event_id: UUID,
    user: User | None = Depends(get_optional_user),
    db: Session = Depends(get_db),
) -> EventPageResponse:
    """Public: what the shared link shows. Keeps answering after the event has ended."""
    event = _public_event(db, event_id)
    return EventPageResponse(
        **_search_fields(db, event, user, sees_offers(db, user)),
        source_locale=event.source_locale,
        ended=event_has_ended(event),
        media=[
            PublicMedia.model_validate(media)
            for media in event.media
            if media.status == MediaStatus.approved
        ],
        hidden_media=[
            OwnMediaResponse.model_validate(media)
            for media in event.media
            if media.status != MediaStatus.approved
        ]
        if user is not None and user.id == event.owner_id
        else None,
    )


def _announce_links(tasks: BackgroundTasks, db: Session, event: Event, urls: list[str]) -> None:
    if urls and check_rate_limit(f"link-mail:{event.owner_id}", LINK_MAILS_PER_HOUR, 3600):
        tasks.add_task(send_to_admins, admin_addresses(db), *new_links_email(event, urls))


@router.post("/{event_id}/report", status_code=status.HTTP_204_NO_CONTENT)
def report_event(
    event_id: UUID,
    body: EventReportRequest,
    request: Request,
    tasks: BackgroundTasks,
    db: Session = Depends(get_db),
) -> None:
    """Public, without an account. Who reported is not stored."""
    if not check_rate_limit(f"event-report:{client_ip(request)}", REPORTS_PER_HOUR, 3600):
        raise HTTPException(status.HTTP_429_TOO_MANY_REQUESTS, detail="too_many_reports")
    event = _public_event(db, event_id)
    open_reports = db.scalar(
        select(func.count()).select_from(EventReport).where(EventReport.event_id == event.id)
    )
    if open_reports < MAX_OPEN_REPORTS:
        db.add(EventReport(event_id=event.id, reason=body.reason, message=body.message.strip()))
        db.commit()
        tasks.add_task(send_to_admins, admin_addresses(db), *report_email(event, body.reason))


@router.post(
    "",
    response_model=EventResponse,
    status_code=status.HTTP_201_CREATED,
    responses=_INPUT_ERRORS,
)
def create_event(
    tasks: BackgroundTasks,
    body: dict[str, Any] = Body(...),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> EventResponse:
    data = _parse_with_pin(dict(body), may_draft=True)
    _assert_external_id_free(db, user.id, data)
    event = Event(owner_id=user.id)
    apply_input(event, data)
    set_tickets(db, event, body)
    check_tickets(db, event)
    new_links = set_media(event, body, trusted=user.role == UserRole.admin)
    db.add(event)
    db.commit()
    db.refresh(event)
    _announce_links(tasks, db, event, new_links)
    return _with_media(event, sees_offer=True)


@router.patch("/{event_id}", response_model=EventResponse, responses=_INPUT_ERRORS)
def update_event(
    event_id: UUID,
    tasks: BackgroundTasks,
    body: dict[str, Any] = Body(...),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> EventResponse:
    event = _owned_event(db, event_id, user)
    # A published event is never taken off the map by an address that is not found.
    data = _parse_with_pin(
        merge_patch(input_from_event(event), body),
        may_draft=event.status != EventStatus.published,
    )
    if event.source != EventSource.user:
        data = settle_imported_offer(data)
    _assert_external_id_free(db, event.owner_id, data, event.id)
    new_links = set_media(event, body, trusted=user.role == UserRole.admin)
    apply_input(event, data)
    set_tickets(db, event, body)
    check_tickets(db, event)
    check_new_end(db, event)
    db.commit()
    db.refresh(event)
    _announce_links(tasks, db, event, new_links)
    return _with_media(event, sees_offer=True)


@router.delete("/{event_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_event(
    event_id: UUID,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> None:
    event = _owned_event(db, event_id, user)
    if event_has_orders(db, event.id):
        raise HTTPException(status.HTTP_409_CONFLICT, detail="event_has_orders")
    db.delete(event)
    db.commit()
