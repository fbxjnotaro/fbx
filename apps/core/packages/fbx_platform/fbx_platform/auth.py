import os
from dataclasses import dataclass

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from fbx_platform.config import get_settings
from fbx_platform.models import User, UserProfile, UserRole

_firebase_initialized = False


def _firebase_modules():
    try:
        import firebase_admin
        from firebase_admin import auth as firebase_auth
        from firebase_admin import credentials
    except ImportError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Firebase Admin SDK not installed. Run: uv sync --group auth",
        ) from exc
    return firebase_admin, firebase_auth, credentials


def _resolve_credentials_path() -> str | None:
    settings = get_settings()
    raw = settings.google_application_credentials or os.environ.get(
        "GOOGLE_APPLICATION_CREDENTIALS"
    )
    if not raw:
        return None
    path = os.path.abspath(os.path.expanduser(raw))
    return path if os.path.isfile(path) else None


def _init_firebase() -> None:
    global _firebase_initialized
    if _firebase_initialized:
        return
    firebase_admin, _, credentials = _firebase_modules()
    settings = get_settings()
    cred_path = _resolve_credentials_path()
    if not cred_path:
        configured = (
            settings.google_application_credentials
            or os.environ.get("GOOGLE_APPLICATION_CREDENTIALS")
            or "(not set)"
        )
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=(
                "Firebase Admin is not configured. Download a service account JSON from "
                "Firebase Console → Project settings → Service accounts → Generate new private key, "
                f"save as core/firebase-service-account.json, and set GOOGLE_APPLICATION_CREDENTIALS "
                f"(configured: {configured})."
            ),
        )
    cred = credentials.Certificate(cred_path)
    firebase_admin.initialize_app(cred, {"projectId": settings.firebase_project_id})
    _firebase_initialized = True


@dataclass
class AuthUser:
    uid: str
    email: str | None
    display_name: str | None
    photo_url: str | None
    email_verified: bool = True
    sign_in_provider: str | None = None


def _assert_email_verified_for_handoff(auth_user: AuthUser) -> None:
    """Block custom-token handoff for unverified email/password sign-ups."""
    if auth_user.sign_in_provider == "password" and not auth_user.email_verified:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="email_not_verified",
        )


def create_custom_token_from_id_token(id_token: str) -> str:
    """Mint a Firebase custom token for Flutter web after Next.js login."""
    auth_user = verify_firebase_token(id_token)
    _assert_email_verified_for_handoff(auth_user)
    _, firebase_auth, _ = _firebase_modules()
    custom = firebase_auth.create_custom_token(auth_user.uid)
    if isinstance(custom, bytes):
        return custom.decode("utf-8")
    return str(custom)


def verify_firebase_token(token: str) -> AuthUser:
    _init_firebase()
    _, firebase_auth, _ = _firebase_modules()
    try:
        decoded = firebase_auth.verify_id_token(token)
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=f"Invalid Firebase token: {exc}",
        ) from exc
    firebase_claims = decoded.get("firebase") or {}
    return AuthUser(
        uid=decoded["uid"],
        email=decoded.get("email"),
        display_name=decoded.get("name"),
        photo_url=decoded.get("picture"),
        email_verified=bool(decoded.get("email_verified")),
        sign_in_provider=firebase_claims.get("sign_in_provider"),
    )


def get_auth_user_from_request(request) -> AuthUser:
    settings = get_settings()
    if settings.auth_allow_test_header:
        test_uid = request.headers.get("X-Test-Uid")
        if test_uid:
            return AuthUser(
                uid=test_uid,
                email=request.headers.get("X-Test-Email"),
                display_name=request.headers.get("X-Test-Name", "Test User"),
                photo_url=None,
            )

    auth_header = request.headers.get("Authorization", "")
    if auth_header.startswith("Bearer "):
        return verify_firebase_token(auth_header[7:])

    raise HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Missing or invalid Authorization",
    )


def upsert_user_from_auth(db: Session, auth_user: AuthUser) -> User:
    user = db.get(User, auth_user.uid)
    if user is None:
        user = User(
            id=auth_user.uid,
            email=auth_user.email,
            display_name=auth_user.display_name,
            photo_url=auth_user.photo_url,
            role=UserRole.common,
        )
        db.add(user)
        profile = UserProfile(user_id=auth_user.uid, interests=[], capabilities={})
        db.add(profile)
    else:
        if auth_user.email:
            user.email = auth_user.email
        if auth_user.display_name:
            user.display_name = auth_user.display_name
        if auth_user.photo_url:
            user.photo_url = auth_user.photo_url
    db.commit()
    db.refresh(user)
    return user
