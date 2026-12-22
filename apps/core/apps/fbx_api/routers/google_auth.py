from fastapi import APIRouter, Depends, Request, Response, status
from fastapi.responses import RedirectResponse
from sqlalchemy.orm import Session

from apps.fbx_api.routers.auth import session_user
from apps.fbx_api.schemas import (
    GoogleLinkRequest,
    GooglePendingResponse,
    GoogleSignupRequest,
    GoogleStartRequest,
    GoogleStartResponse,
    GoogleTicketRequest,
    SessionUserResponse,
)
from fbx_platform import auth, google_auth
from fbx_platform.config import get_settings
from fbx_platform.database import get_db

router = APIRouter(tags=["google-auth"])


@router.post("/auth/google/start", response_model=GoogleStartResponse)
def start(body: GoogleStartRequest, response: Response, db: Session = Depends(get_db)) -> GoogleStartResponse:
    url, browser = google_auth.start(db, body.locale)
    settings = get_settings()
    response.set_cookie(
        google_auth.BROWSER_COOKIE,
        browser,
        max_age=settings.google_attempt_valid_minutes * 60,
        httponly=True,
        secure=settings.session_cookie_secure,
        samesite="lax",
        path=google_auth.BROWSER_COOKIE_PATH,
    )
    return GoogleStartResponse(authorize_url=url)


@router.get("/auth/google/callback", include_in_schema=False)
def callback(
    request: Request,
    db: Session = Depends(get_db),
    state: str | None = None,
    code: str | None = None,
    error: str | None = None,
) -> RedirectResponse:
    result = google_auth.callback(
        db, state, code, error, request.cookies.get(google_auth.BROWSER_COOKIE)
    )
    settings = get_settings()
    response = RedirectResponse(result.location, status_code=status.HTTP_303_SEE_OTHER)
    response.delete_cookie(
        google_auth.BROWSER_COOKIE,
        path=google_auth.BROWSER_COOKIE_PATH,
        secure=settings.session_cookie_secure,
        httponly=True,
    )
    if result.session_token:
        auth.set_session_cookie(response, result.session_token)
    response.headers["Cache-Control"] = "no-store"
    response.headers["Referrer-Policy"] = "no-referrer"
    return response


@router.post("/auth/google/pending", response_model=GooglePendingResponse)
def pending(body: GoogleTicketRequest, db: Session = Depends(get_db)) -> GooglePendingResponse:
    return GooglePendingResponse(**google_auth.pending(db, body.ticket))


@router.post("/auth/google/signup", response_model=SessionUserResponse)
def signup(
    body: GoogleSignupRequest, response: Response, db: Session = Depends(get_db)
) -> SessionUserResponse:
    user, token = google_auth.signup(db, body.ticket, body.name, body.email, body.accept_terms)
    auth.set_session_cookie(response, token)
    return session_user(user)


@router.post("/auth/google/link", response_model=SessionUserResponse)
def link(body: GoogleLinkRequest, response: Response, db: Session = Depends(get_db)) -> SessionUserResponse:
    user, token = google_auth.link_with_password(db, body.ticket, body.email, body.password)
    auth.set_session_cookie(response, token)
    return session_user(user)
