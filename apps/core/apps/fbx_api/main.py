import asyncio
import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager, suppress
from dataclasses import asdict

import stripe
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from apps.fbx_api.middleware import AuthRateLimitMiddleware

logger = logging.getLogger(__name__)
from apps.fbx_api.routers import (
    account_closure,
    admin,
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
    plus,
    second_factor,
    sellers,
    tickets,
    users,
    webhooks,
)
from fbx_platform.config import get_settings
from fbx_platform.database import SessionLocal
from fbx_platform.event_expiry import archive_ended_published_events
from fbx_platform.event_input import EventInputError
from fbx_platform.plus_mail import send_new_offers
from fbx_platform.ticket_orders import cancel_expired_orders
from fbx_platform.ticket_payouts import release_payouts

settings = get_settings()


def _archive_ended_events_once() -> int:
    with SessionLocal() as db:
        return archive_ended_published_events(db)


async def _archive_ended_events_loop(interval_seconds: int) -> None:
    while True:
        try:
            archived = await asyncio.to_thread(_archive_ended_events_once)
            if archived:
                logger.info("Archived %s published events whose end is past", archived)
        except Exception:
            logger.exception("Failed to archive ended published events")
        await asyncio.sleep(interval_seconds)


def _send_new_offers_once() -> int:
    with SessionLocal() as db:
        return send_new_offers(db)


def _cancel_expired_orders_once() -> int:
    with SessionLocal() as db:
        return cancel_expired_orders(db)


async def _cancel_expired_orders_loop(interval_seconds: int) -> None:
    while True:
        try:
            canceled = await asyncio.to_thread(_cancel_expired_orders_once)
            if canceled:
                logger.info("Canceled %s expired ticket orders", canceled)
        except Exception:
            logger.exception("Failed to cancel expired ticket orders")
        await asyncio.sleep(interval_seconds)


def _release_payouts_once() -> int:
    with SessionLocal() as db:
        return release_payouts(db)


async def _release_payouts_loop(interval_seconds: int) -> None:
    while True:
        try:
            sent = await asyncio.to_thread(_release_payouts_once)
            if sent:
                logger.info("Sent %s ticket payouts to sellers", sent)
        except Exception:
            logger.exception("Failed to send ticket payouts")
        await asyncio.sleep(interval_seconds)


async def _send_new_offers_loop(interval_seconds: int) -> None:
    while True:
        try:
            sent = await asyncio.to_thread(_send_new_offers_once)
            if sent:
                logger.info("Sent %s fbx Plus e-mails about new events", sent)
        except Exception:
            logger.exception("Failed to send fbx Plus e-mails about new events")
        await asyncio.sleep(interval_seconds)


@asynccontextmanager
async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
    tasks: list[asyncio.Task[None]] = []
    if settings.event_archive_interval_seconds > 0:
        tasks.append(
            asyncio.create_task(_archive_ended_events_loop(settings.event_archive_interval_seconds))
        )
    if settings.plus_digest_interval_seconds > 0:
        tasks.append(
            asyncio.create_task(_send_new_offers_loop(settings.plus_digest_interval_seconds))
        )
    if settings.ticket_order_sweep_interval_seconds > 0:
        tasks.append(
            asyncio.create_task(
                _cancel_expired_orders_loop(settings.ticket_order_sweep_interval_seconds)
            )
        )
    if settings.ticket_payout_interval_seconds > 0:
        tasks.append(
            asyncio.create_task(_release_payouts_loop(settings.ticket_payout_interval_seconds))
        )
    try:
        yield
    finally:
        for task in tasks:
            task.cancel()
            with suppress(asyncio.CancelledError):
                await task


app = FastAPI(
    title="FBX Core API",
    version="0.1.0",
    description="Functional Box Core Platform",
    lifespan=lifespan,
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
app.include_router(second_factor.router, prefix="/v1")
app.include_router(account_closure.router, prefix="/v1")
app.include_router(i18n.router, prefix="/v1")
app.include_router(users.router, prefix="/v1")
app.include_router(tickets.router, prefix="/v1")
app.include_router(events.router, prefix="/v1")
app.include_router(admin.router, prefix="/v1")
app.include_router(businesses.router, prefix="/v1")
app.include_router(connect_embedded.router, prefix="/v1")
app.include_router(payments.router, prefix="/v1")
app.include_router(platform.router, prefix="/v1")
app.include_router(billing.router, prefix="/v1")
app.include_router(plus.router, prefix="/v1")
app.include_router(sellers.router, prefix="/v1")
app.include_router(memberships.router, prefix="/v1")
app.include_router(webhooks.router, prefix="/v1")
