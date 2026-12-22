import logging
from dataclasses import asdict

import stripe
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from apps.fbx_api.middleware import AuthRateLimitMiddleware

logger = logging.getLogger(__name__)
from apps.fbx_api.routers import (
    auth,
    billing,
    businesses,
    connect_embedded,
    events,
    google_auth,
    health,
    i18n,
    memberships,
    payments,
    platform,
    users,
    webhooks,
)
from fbx_platform.config import get_settings
from fbx_platform.event_input import EventInputError

settings = get_settings()

app = FastAPI(
    title="FBX Core API",
    version="0.1.0",
    description="Functional Box Core Platform",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.add_middleware(AuthRateLimitMiddleware)


@app.exception_handler(StarletteHTTPException)
async def http_exception_handler(
    request: Request, exc: StarletteHTTPException
) -> JSONResponse:
    return JSONResponse(status_code=exc.status_code, content={"detail": exc.detail})


@app.exception_handler(EventInputError)
async def event_input_exception_handler(request: Request, exc: EventInputError) -> JSONResponse:
    return JSONResponse(
        status_code=422,
        content={"errors": [asdict(error) for error in exc.errors]},
    )


@app.exception_handler(stripe.StripeError)
async def stripe_exception_handler(
    request: Request, exc: stripe.StripeError
) -> JSONResponse:
    message = getattr(exc, "user_message", None) or str(exc)
    logger.warning("Stripe error on %s: %s", request.url.path, message)
    return JSONResponse(status_code=502, content={"detail": message})


@app.exception_handler(Exception)
async def unhandled_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    logger.exception("Unhandled error on %s", request.url.path)
    return JSONResponse(
        status_code=500,
        content={"detail": "Internal server error"},
    )


app.include_router(health.router)
app.include_router(auth.router, prefix="/v1")
app.include_router(google_auth.router, prefix="/v1")
app.include_router(i18n.router, prefix="/v1")
app.include_router(users.router, prefix="/v1")
app.include_router(events.router, prefix="/v1")
app.include_router(businesses.router, prefix="/v1")
app.include_router(connect_embedded.router, prefix="/v1")
app.include_router(payments.router, prefix="/v1")
app.include_router(platform.router, prefix="/v1")
app.include_router(billing.router, prefix="/v1")
app.include_router(memberships.router, prefix="/v1")
app.include_router(webhooks.router, prefix="/v1")
