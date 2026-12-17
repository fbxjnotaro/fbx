from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import JSONResponse

from fbx_platform.config import get_settings
from fbx_platform.rate_limit import check_rate_limit

AUTH_CUSTOM_TOKEN_PATH = "/v1/auth/custom-token"


def _client_ip(request: Request) -> str:
    forwarded = request.headers.get("x-forwarded-for")
    if forwarded:
        return forwarded.split(",")[0].strip()
    if request.client:
        return request.client.host
    return "unknown"


class AuthRateLimitMiddleware(BaseHTTPMiddleware):
    """Throttle unauthenticated auth endpoints by IP."""

    async def dispatch(self, request: Request, call_next):
        if (
            request.method == "POST"
            and request.url.path.rstrip("/") == AUTH_CUSTOM_TOKEN_PATH
        ):
            settings = get_settings()
            ip = _client_ip(request)
            if not check_rate_limit(
                f"auth:custom-token:{ip}",
                settings.auth_custom_token_rate_limit,
                settings.auth_rate_limit_window_seconds,
            ):
                return JSONResponse(
                    status_code=429,
                    content={"detail": "Too many requests. Please wait and try again."},
                )
        return await call_next(request)
