from fastapi import APIRouter, Depends, Response, status
from sqlalchemy.orm import Session

from apps.fbx_api.deps import Authenticated, optional_session, require_session
from apps.fbx_api.schemas import (
    AcceptedResponse,
    EmailRequest,
    CredentialsRequest,
    PasswordResetConfirm,
    SessionUserResponse,
    TokenRequest,
)
from fbx_platform import auth
from fbx_platform.database import get_db
from fbx_platform.models import User

router = APIRouter(tags=["auth"])


def session_user(user: User) -> SessionUserResponse:
    return SessionUserResponse(
        id=user.id,
        email=user.email,
        display_name=user.display_name,
        email_verified=user.email_verified_at is not None,
        role=user.role,
    )


@router.post("/auth/login", response_model=SessionUserResponse)
def login(body: CredentialsRequest, response: Response, db: Session = Depends(get_db)) -> SessionUserResponse:
    user = auth.authenticate(db, body.email, body.password)
    token = auth.start_session(db, user)
    db.commit()
    auth.set_session_cookie(response, token)
    return session_user(user)


@router.post("/auth/register", response_model=AcceptedResponse, status_code=status.HTTP_202_ACCEPTED)
def register(body: CredentialsRequest, db: Session = Depends(get_db)) -> AcceptedResponse:
    auth.register(db, body.email, body.password)
    return AcceptedResponse()


@router.post("/auth/logout", status_code=status.HTTP_204_NO_CONTENT)
def logout(
    response: Response,
    db: Session = Depends(get_db),
    current: Authenticated | None = Depends(optional_session),
) -> None:
    if current is not None:
        auth.revoke_session(current.session)
        db.commit()
    auth.clear_session_cookie(response)


@router.post("/auth/verify-email", status_code=status.HTTP_204_NO_CONTENT)
def verify_email(body: TokenRequest, db: Session = Depends(get_db)) -> None:
    auth.confirm_email(db, body.token)


@router.post(
    "/auth/verify-email/resend",
    response_model=AcceptedResponse,
    status_code=status.HTTP_202_ACCEPTED,
)
def resend_verification(body: EmailRequest, db: Session = Depends(get_db)) -> AcceptedResponse:
    auth.resend_verification(db, body.email)
    return AcceptedResponse()


@router.post("/auth/password-reset", response_model=AcceptedResponse, status_code=status.HTTP_202_ACCEPTED)
def request_password_reset(body: EmailRequest, db: Session = Depends(get_db)) -> AcceptedResponse:
    auth.request_password_reset(db, body.email)
    return AcceptedResponse()


@router.post("/auth/password-reset/confirm", status_code=status.HTTP_204_NO_CONTENT)
def confirm_password_reset(body: PasswordResetConfirm, db: Session = Depends(get_db)) -> None:
    auth.confirm_password_reset(db, body.token, body.password)


@router.get("/me", response_model=SessionUserResponse)
def me(current: Authenticated = Depends(require_session)) -> SessionUserResponse:
    """The cookie session only; X-Test-Uid impersonation never counts as signed in here."""
    return session_user(current.user)
