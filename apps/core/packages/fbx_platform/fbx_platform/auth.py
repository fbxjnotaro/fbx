"""Core-owned accounts: e-mail/password, HttpOnly session cookies, single-use e-mail tokens."""

from datetime import datetime, timedelta, timezone

from fastapi import HTTPException, Response, status
from sqlalchemy import select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from fbx_platform.config import get_settings
from fbx_platform.mailer import send_email
from fbx_platform.models import (
    EmailVerification,
    PasswordReset,
    User,
    UserProfile,
    UserSession,
    UserStatus,
)
from fbx_platform.security import (
    hash_password,
    hash_token,
    new_token,
    normalize_email,
    verify_password,
)


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


def get_user_by_email(db: Session, email: str) -> User | None:
    return db.scalar(select(User).where(User.email == email.strip().lower()))


def authenticate(db: Session, email: str, password: str) -> User:
    """Wrong password and unknown e-mail fail the same way; only the password holder learns it is unverified."""
    user = get_user_by_email(db, email)
    if (
        not verify_password(user.password_hash if user else None, password)
        or user.status != UserStatus.active
    ):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="invalid_credentials")
    if user.email_verified_at is None:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="email_not_verified")
    return user


def start_session(db: Session, user: User) -> str:
    settings = get_settings()
    token = new_token()
    now = utcnow()
    db.add(
        UserSession(
            token_hash=hash_token(token),
            user_id=user.id,
            last_seen_at=now,
            expires_at=now + timedelta(hours=settings.session_absolute_hours),
        )
    )
    return token


def resolve_session(db: Session, token: str) -> tuple[UserSession, User] | None:
    settings = get_settings()
    now = utcnow()
    row = db.execute(
        select(
            UserSession,
            User,
            (UserSession.last_seen_at < now - timedelta(minutes=1)).label("stale"),
        )
        .join(User, User.id == UserSession.user_id)
        .where(
            UserSession.token_hash == hash_token(token),
            UserSession.revoked_at.is_(None),
            UserSession.expires_at > now,
            UserSession.last_seen_at > now - timedelta(minutes=settings.session_idle_minutes),
            User.status == UserStatus.active,
        )
    ).first()
    if row is None:
        return None
    session, user, stale = row
    if stale:
        session.last_seen_at = now
        db.commit()
    return session, user


def revoke_session(session: UserSession) -> None:
    session.revoked_at = utcnow()


def revoke_user_sessions(db: Session, user_id: str) -> None:
    db.execute(
        update(UserSession)
        .where(UserSession.user_id == user_id, UserSession.revoked_at.is_(None))
        .values(revoked_at=utcnow())
        .execution_options(synchronize_session=False)
    )


def set_session_cookie(response: Response, token: str) -> None:
    settings = get_settings()
    response.set_cookie(
        settings.session_cookie_name,
        token,
        max_age=settings.session_absolute_hours * 3600,
        httponly=True,
        secure=settings.session_cookie_secure,
        samesite="lax",
        path="/",
    )


def clear_session_cookie(response: Response) -> None:
    settings = get_settings()
    response.delete_cookie(
        settings.session_cookie_name,
        httponly=True,
        secure=settings.session_cookie_secure,
        samesite="lax",
        path="/",
    )


def register(db: Session, email: str, password: str) -> None:
    """Sign-up never starts a session and answers the same for a new or a known address.

    A new address gets an unverified account and a confirmation e-mail. A known address keeps its
    credentials: an unverified one gets a fresh confirmation, any other gets login/reset guidance.
    """
    email = normalize_email(email)
    password_hash = hash_password(password)
    existing = get_user_by_email(db, email)
    if existing is not None:
        _existing_signup(db, existing)
        return
    user = User(email=email, password_hash=password_hash)
    try:
        db.add(user)
        db.flush()
        db.add(UserProfile(user_id=user.id, interests=[], capabilities={}))
        token = _new_verification(db, user)
        db.commit()
    except IntegrityError:
        db.rollback()
        existing = get_user_by_email(db, email)
        if existing is None:
            raise
        _existing_signup(db, existing)
        return
    _send_verification(user.email, token)


def _existing_signup(db: Session, user: User) -> None:
    if user.status != UserStatus.active:
        return
    if user.password_hash is not None and user.email_verified_at is None:
        token = _new_verification(db, user)
        db.commit()
        _send_verification(user.email, token)
        return
    _send_signup_guidance(user.email)


def resend_verification(db: Session, email: str) -> None:
    user = get_user_by_email(db, email)
    if (
        user is None
        or user.status != UserStatus.active
        or user.email_verified_at is not None
    ):
        return
    token = _new_verification(db, user)
    db.commit()
    _send_verification(user.email, token)


def _new_verification(db: Session, user: User) -> str:
    """Issuing a link retires the earlier ones, so only the newest e-mail works."""
    db.execute(
        update(EmailVerification)
        .where(EmailVerification.user_id == user.id, EmailVerification.used_at.is_(None))
        .values(used_at=utcnow())
        .execution_options(synchronize_session=False)
    )
    token = new_token()
    db.add(
        EmailVerification(
            token_hash=hash_token(token),
            user_id=user.id,
            expires_at=utcnow()
            + timedelta(hours=get_settings().email_verification_valid_hours),
        )
    )
    return token


def confirm_email(db: Session, token: str) -> None:
    now = utcnow()
    user_id = db.scalar(
        update(EmailVerification)
        .where(
            EmailVerification.token_hash == hash_token(token),
            EmailVerification.used_at.is_(None),
            EmailVerification.expires_at > now,
        )
        .values(used_at=now)
        .returning(EmailVerification.user_id)
        .execution_options(synchronize_session=False)
    )
    if user_id is None:
        db.rollback()
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="verification_invalid")
    db.execute(
        update(User)
        .where(User.id == user_id, User.email_verified_at.is_(None))
        .values(email_verified_at=now)
        .execution_options(synchronize_session=False)
    )
    db.commit()


def request_password_reset(db: Session, email: str) -> None:
    user = get_user_by_email(db, email)
    if user is None or user.status != UserStatus.active:
        return
    settings = get_settings()
    token = new_token()
    db.add(
        PasswordReset(
            token_hash=hash_token(token),
            user_id=user.id,
            expires_at=utcnow() + timedelta(minutes=settings.password_reset_valid_minutes),
        )
    )
    db.commit()
    send_email(
        user.email,
        "Functional Box: reset your password",
        f"Choose a new password: {_web_link('reset-password', token)}\n\n"
        f"The link works once and expires in {settings.password_reset_valid_minutes} minutes. "
        "If you did not ask for it, ignore this e-mail.",
    )


def confirm_password_reset(db: Session, token: str, password: str) -> None:
    """The link reached this inbox, so the address counts as verified; every open session ends."""
    password_hash = hash_password(password)
    now = utcnow()
    user_id = db.scalar(
        update(PasswordReset)
        .where(
            PasswordReset.token_hash == hash_token(token),
            PasswordReset.used_at.is_(None),
            PasswordReset.expires_at > now,
        )
        .values(used_at=now)
        .returning(PasswordReset.user_id)
        .execution_options(synchronize_session=False)
    )
    if user_id is None:
        db.rollback()
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="reset_token_invalid")
    user = db.get(User, user_id)
    user.password_hash = password_hash
    if user.email_verified_at is None:
        user.email_verified_at = now
    revoke_user_sessions(db, user_id)
    db.commit()


def upsert_test_user(
    db: Session, uid: str, email: str | None, display_name: str | None
) -> User:
    """Local/test identity from X-Test-* headers; only reachable with AUTH_ALLOW_TEST_HEADER."""
    user = db.get(User, uid)
    if user is None:
        user = User(id=uid, email=email, display_name=display_name)
        db.add(user)
        db.add(UserProfile(user_id=uid, interests=[], capabilities={}))
    else:
        if email:
            user.email = email
        if display_name:
            user.display_name = display_name
    db.commit()
    db.refresh(user)
    return user


def _web_link(page: str, token: str) -> str:
    """The token rides in the fragment, which browsers never send to a server or write to its logs."""
    base = get_settings().public_web_url.rstrip("/")
    return f"{base}/{page}#token={token}"


def issue_verification(db: Session, user: User) -> str:
    """Creates a fresh confirmation token. The caller commits, then sends the mail."""
    return _new_verification(db, user)


def send_verification_email(email: str, token: str) -> None:
    _send_verification(email, token)


def _send_verification(email: str, token: str) -> None:
    hours = get_settings().email_verification_valid_hours
    send_email(
        email,
        "Functional Box: confirm your e-mail",
        f"Confirm your e-mail address: {_web_link('verify-email', token)}\n\n"
        f"The link works once and expires in {hours} hours.",
    )


def _send_signup_guidance(email: str) -> None:
    base = get_settings().public_web_url.rstrip("/")
    send_email(
        email,
        "Functional Box: you already have an account",
        "Someone tried to sign up with this address, which already has an account.\n\n"
        f"Log in: {base}/login\nForgot your password? {base}/forgot-password",
    )
