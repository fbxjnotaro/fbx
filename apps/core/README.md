# FBX Core API

FastAPI + PostgreSQL backend for Functional Box. Python tooling uses **[uv](https://docs.astral.sh/uv/)** (not pip).

## Prerequisites

- [uv](https://docs.astral.sh/uv/getting-started/installation/)
- Docker (for Postgres)

## Local setup

```bash
cd apps/core
cp .env.example .env
# Edit .env (session cookie, Stripe, optional Resend)

uv sync --group dev

uv run alembic upgrade head
uv run uvicorn apps.fbx_api.main:app --reload --host 0.0.0.0 --port 8000
```

Auth is Core-owned: Argon2 passwords and an HttpOnly `fbx_session` cookie (same pattern as Taskoff). The web app reaches these routes same-origin via a Next `/v1` rewrite.

Outbound mail (verify / password reset / signup guidance) uses Resend when `RESEND_API_KEY` and `EMAIL_FROM` are set in `.env`; otherwise Core prints to the console and keeps messages in `mailer.outbox` (local/dev).

## CEO (the single Admin)

fbx has one platform Admin: the CEO that `provision-ceo` creates. Put the e-mail in the untracked `apps/core/.env` (see `.env.example`), never in the repository:

```bash
# from the repo root, after docker compose up
# set FBX_CEO_EMAIL=... in apps/core/.env, then recreate core so the container sees it
docker compose up -d --force-recreate core
docker compose exec core python -m fbx_platform.cli provision-ceo
```

If you started only Core with `apps/core/docker-compose.yml`, the service name is `api`:

```bash
cd apps/core
docker compose exec api python -m fbx_platform.cli provision-ceo
```

Without Docker, from `apps/core` after `uv sync` and `alembic upgrade head`:

```bash
uv run python -m fbx_platform.cli provision-ceo
```

The command creates that user, or promotes an existing account, with `role=admin`, a verified e-mail, and a password. Log in with the session cookie (`POST /v1/auth/login`). If `FBX_CEO_PASSWORD` is empty and the account has no password yet, the command prints a generated password once. Running it again changes nothing once the CEO is an active Admin. The admin panel is not part of this command.

## Ended events

`GET /v1/events/search` and `on_map` hide a published public event once its end is past. An event that has started and not ended stays visible. If `ends_at` is missing, the end is `starts_at`.

While Core is running it archives those published rows on a schedule (`EVENT_ARCHIVE_INTERVAL_SECONDS`, default 300; `0` disables the loop). The same pass is:

```bash
uv run python -m fbx_platform.cli archive-ended-events
```

The job updates every matching published row, not only events inside one map search. A later upsert with `active=1` can set `published` again; the date filter still keeps a past event off the map.

## fbx Plus

CHF 4.90 per month or CHF 39 per year, on the web, in Stripe test mode. Checkout, card and cancellation stay on our pages; Stripe is only the payment API. Rules, endpoints and webhook events: [concepts/subscriptions.md](../../concepts/subscriptions.md#fbx-plus).

With a test `STRIPE_SECRET_KEY` in `.env`, create or reuse the product and its two prices, then copy the printed ids into `.env`:

```bash
uv run python -m fbx_platform.cli setup-plus-stripe
```

Set `PLUS_ENABLED=true` in `.env` to switch Plus on. It is off by default: nobody can buy it, the site does not link to it, and everyone sees which events have free food or drink.

The command refuses a live key. Test paid flows without a Stripe account:

```bash
uv run pytest tests/test_plus.py   # real Stripe SDK against tests/fake_stripe.py
```

## Docker Compose

```bash
cp .env.example .env
docker compose up --build
```

API: http://localhost:8000  
Docs: http://localhost:8000/docs  
Health: http://localhost:8000/health

## Tests

```bash
uv sync --group dev
uv run pytest
```

Tests use `X-Test-Uid` headers (`AUTH_ALLOW_TEST_HEADER=true`) when a real session cookie is not set.

## Dependency groups

| Group | Purpose |
|-------|---------|
| (default) | FastAPI, SQLAlchemy, Postgres driver, argon2-cffi |
| `dev` | pytest, httpx |

## Partner event API

Requires `role=partner` on user (set in DB). The CEO Admin is created by `provision-ceo` and is not a Partner. Create events with `POST /v1/events` and a valid session cookie or test headers.
