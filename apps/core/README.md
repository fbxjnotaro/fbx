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

Requires `role=partner` on user (set in DB or future admin). Create events with `POST /v1/events` and a valid session cookie or test headers.
