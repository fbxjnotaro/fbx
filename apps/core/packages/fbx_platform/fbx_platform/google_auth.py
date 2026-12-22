"""Google OpenID Connect on top of the Core session cookie.

A Google identity signs in only to the account it was linked to. A matching
e-mail never links by itself. Linking needs that account's password.
"""

from __future__ import annotations

import base64
import hashlib
import hmac
import json
import logging
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass
from datetime import timedelta

import jwt
from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from fbx_platform import auth
from fbx_platform.config import get_settings
from fbx_platform.models import GoogleIdentity, GoogleLogin, User, UserProfile, UserStatus
from fbx_platform.security import hash_token, new_token, normalize_email

logger = logging.getLogger(__name__)

GOOGLE_ISSUERS = ("https://accounts.google.com", "accounts.google.com")
GOOGLE_MAIL_DOMAINS = ("gmail.com", "googlemail.com")
BROWSER_COOKIE = "fbx_google"
BROWSER_COOKIE_PATH = "/v1/auth/google"
AUTHORIZE_ENDPOINT = "https://accounts.google.com/o/oauth2/v2/auth"
TOKEN_ENDPOINT = "https://oauth2.googleapis.com/token"
JWKS_URL = "https://www.googleapis.com/oauth2/v3/certs"


@dataclass(frozen=True)
class GoogleIdentityClaims:
    issuer: str
    subject: str
    email: str | None
    email_trusted: bool
    name: str | None


class GoogleAuthError(Exception):
    """Google could not be reached or its answer cannot be trusted."""


@dataclass
class CallbackResult:
    path: str
    status: str
    ticket: str | None = None
    session_token: str | None = None

    @property
    def location(self) -> str:
        fragment = {"google": self.status, **({"ticket": self.ticket} if self.ticket else {})}
        base = get_settings().public_web_url.rstrip("/")
        return f"{base}{self.path}#{urllib.parse.urlencode(fragment)}"


def google_configured() -> bool:
    settings = get_settings()
    return bool(settings.google_client_id and settings.google_client_secret)


def redirect_uri() -> str:
    return f"{get_settings().public_web_url.rstrip('/')}/v1/auth/google/callback"


def pkce_challenge(verifier: str) -> str:
    digest = hashlib.sha256(verifier.encode()).digest()
    return base64.urlsafe_b64encode(digest).rstrip(b"=").decode()


def start(db: Session, locale: str) -> tuple[str, str]:
    if not google_configured():
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="provider_unavailable")
    settings = get_settings()
    state, verifier, nonce, browser = new_token(), new_token(), new_token(), new_token()
    db.add(
        GoogleLogin(
            state_hash=hash_token(state),
            browser_hash=hash_token(browser),
            code_verifier=verifier,
            nonce=nonce,
            locale=locale[:16] or "en",
            expires_at=auth.utcnow() + timedelta(minutes=settings.google_attempt_valid_minutes),
        )
    )
    db.commit()
    query = {
        "client_id": settings.google_client_id,
        "redirect_uri": redirect_uri(),
        "response_type": "code",
        "scope": "openid email profile",
        "state": state,
        "nonce": nonce,
        "code_challenge": pkce_challenge(verifier),
        "code_challenge_method": "S256",
        "prompt": "select_account",
        "hl": locale or "en",
    }
    return f"{AUTHORIZE_ENDPOINT}?{urllib.parse.urlencode(query)}", browser


def callback(
    db: Session,
    state: str | None,
    code: str | None,
    error: str | None,
    browser: str | None,
) -> CallbackResult:
    attempt = db.scalar(
        select(GoogleLogin)
        .where(GoogleLogin.state_hash == hash_token(state or ""))
        .with_for_update()
    )
    now = auth.utcnow()
    if attempt is None or attempt.used_at is not None or _expired(attempt.expires_at, now):
        return CallbackResult("/login", "expired")
    verifier = attempt.code_verifier
    nonce = attempt.nonce
    attempt.used_at = now
    attempt.code_verifier = None
    db.commit()
    if not hmac.compare_digest(attempt.browser_hash, hash_token(browser or "")):
        return CallbackResult("/login", "expired")
    if error:
        return CallbackResult("/login", "cancelled" if error == "access_denied" else "unavailable")
    if not google_configured() or not code or not verifier:
        return CallbackResult("/login", "unavailable")
    try:
        identity = identify(code=code, code_verifier=verifier, nonce=nonce)
    except GoogleAuthError as failure:
        logger.warning("Google sign-in failed: %s", failure)
        return CallbackResult("/login", "unavailable")

    linked = db.scalar(
        select(GoogleIdentity).where(
            GoogleIdentity.issuer == identity.issuer,
            GoogleIdentity.subject == identity.subject,
        )
    )
    if linked is not None:
        user = db.get(User, linked.user_id)
        if user is None or user.status != UserStatus.active:
            return CallbackResult("/login", "account_unavailable")
        linked.last_used_at = now
        token = auth.start_session(db, user)
        db.commit()
        return CallbackResult("/login", "signed_in", session_token=token)

    ticket = new_token()
    email = _safe_email(identity.email)
    attempt.outcome = "link_required" if email and auth.get_user_by_email(db, email) else "signup"
    attempt.ticket_hash = hash_token(ticket)
    attempt.ticket_expires_at = now + timedelta(minutes=get_settings().google_ticket_valid_minutes)
    attempt.issuer, attempt.subject = identity.issuer, identity.subject
    attempt.email = email
    attempt.email_trusted = bool(identity.email_trusted and email)
    attempt.name = (identity.name or "").strip()[:120] or None
    db.commit()
    path = "/signup" if attempt.outcome == "signup" else "/login"
    return CallbackResult(path, attempt.outcome, ticket=ticket)


def pending(db: Session, ticket: str) -> dict:
    attempt = _pending(db, ticket)
    return {
        "outcome": attempt.outcome,
        "email": attempt.email,
        "name": attempt.name,
        "email_trusted": attempt.email_trusted,
    }


def signup(db: Session, ticket: str, name: str, email: str, accept_terms: bool) -> tuple[User, str]:
    if not accept_terms:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_CONTENT, detail="terms_required")
    name = name.strip()
    if not name:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_CONTENT, detail="name_required")
    email = normalize_email(email)
    attempt = _pending(db, ticket, lock=True)
    if attempt.outcome != "signup":
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="link_required")
    if auth.get_user_by_email(db, email) is not None:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="account_exists")
    now = auth.utcnow()
    trusted = bool(attempt.email_trusted and email == attempt.email)
    user = User(
        email=email,
        password_hash=None,
        display_name=name,
        email_verified_at=now if trusted else None,
    )
    verification = None
    try:
        db.add(user)
        db.flush()
        db.add(UserProfile(user_id=user.id, interests=[], capabilities={}))
        db.add(
            GoogleIdentity(
                user_id=user.id,
                issuer=attempt.issuer,
                subject=attempt.subject,
                last_used_at=now,
            )
        )
        if not trusted:
            verification = auth.issue_verification(db, user)
        _complete(attempt)
        token = auth.start_session(db, user)
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="account_exists") from None
    if verification:
        auth.send_verification_email(user.email, verification)
    return user, token


def link_with_password(db: Session, ticket: str, email: str, password: str) -> tuple[User, str]:
    user = auth.authenticate(db, email, password)
    attempt = _pending(db, ticket, lock=True)
    if attempt.email and normalize_email(email) != attempt.email:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="invalid_credentials")
    existing = db.scalar(select(GoogleIdentity).where(GoogleIdentity.user_id == user.id))
    if existing is not None:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="provider_already_linked")
    db.add(
        GoogleIdentity(
            user_id=user.id,
            issuer=attempt.issuer,
            subject=attempt.subject,
            last_used_at=auth.utcnow(),
        )
    )
    _complete(attempt)
    token = auth.start_session(db, user)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="identity_taken") from None
    return user, token


def identify(*, code: str, code_verifier: str, nonce: str) -> GoogleIdentityClaims:
    settings = get_settings()
    tokens = _request_json(
        TOKEN_ENDPOINT,
        form={
            "code": code,
            "client_id": settings.google_client_id,
            "client_secret": settings.google_client_secret,
            "redirect_uri": redirect_uri(),
            "grant_type": "authorization_code",
            "code_verifier": code_verifier,
        },
    )
    id_token = tokens.get("id_token")
    if not isinstance(id_token, str):
        raise GoogleAuthError("Google returned no ID token")
    return identity_from_id_token(id_token, nonce)


def identity_from_id_token(id_token: str, nonce: str) -> GoogleIdentityClaims:
    settings = get_settings()
    try:
        claims = jwt.decode(
            id_token,
            _signing_key(id_token),
            algorithms=["RS256"],
            audience=settings.google_client_id,
            options={"require": ["iss", "sub", "aud", "exp", "iat"]},
        )
    except jwt.InvalidTokenError as error:
        raise GoogleAuthError(f"Google ID token rejected: {type(error).__name__}") from None
    if claims["iss"] not in GOOGLE_ISSUERS:
        raise GoogleAuthError("Google ID token has another issuer")
    if claims.get("nonce") != nonce:
        raise GoogleAuthError("Google ID token nonce does not match")
    if not isinstance(claims["sub"], str) or not claims["sub"]:
        raise GoogleAuthError("Google ID token has no subject")
    email = claims.get("email") if isinstance(claims.get("email"), str) else None
    domain = email.rsplit("@", 1)[-1].lower() if email else ""
    trusted = claims.get("email_verified") is True and (
        domain in GOOGLE_MAIL_DOMAINS or bool(claims.get("hd"))
    )
    name = claims.get("name") if isinstance(claims.get("name"), str) else None
    return GoogleIdentityClaims(
        issuer="https://accounts.google.com",
        subject=str(claims["sub"]),
        email=email,
        email_trusted=trusted,
        name=name,
    )


def _signing_key(id_token: str):
    try:
        return jwt.PyJWKClient(JWKS_URL, cache_keys=True, lifespan=3600, timeout=10).get_signing_key_from_jwt(
            id_token
        ).key
    except jwt.PyJWKClientError as error:
        raise GoogleAuthError(f"Google signing key: {type(error).__name__}") from None


def _request_json(url: str, *, form: dict[str, str]) -> dict:
    request = urllib.request.Request(
        url,
        data=urllib.parse.urlencode(form).encode(),
        headers={"Accept": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=10) as response:
            return json.loads(response.read())
    except urllib.error.HTTPError as error:
        raise GoogleAuthError(f"{url} answered {error.code}") from None
    except (urllib.error.URLError, TimeoutError, ValueError) as error:
        raise GoogleAuthError(f"{url}: {type(error).__name__}") from None


def _pending(db: Session, ticket: str, lock: bool = False) -> GoogleLogin:
    query = select(GoogleLogin).where(
        GoogleLogin.ticket_hash == hash_token(ticket),
        GoogleLogin.completed_at.is_(None),
        GoogleLogin.ticket_expires_at > auth.utcnow(),
    )
    attempt = db.scalar(query.with_for_update() if lock else query)
    if attempt is None:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="google_ticket_invalid")
    return attempt


def _complete(attempt: GoogleLogin) -> None:
    attempt.completed_at = auth.utcnow()
    attempt.email = attempt.name = attempt.subject = None


def _safe_email(value: str | None) -> str | None:
    try:
        return normalize_email(value) if value else None
    except HTTPException:
        return None


def _expired(expires_at, now) -> bool:
    if expires_at.tzinfo is None:
        expires_at = expires_at.replace(tzinfo=now.tzinfo)
    return expires_at <= now
