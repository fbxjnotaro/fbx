# FBX Core API

FastAPI + PostgreSQL backend for Functional Box. Python tooling uses **[uv](https://docs.astral.sh/uv/)** (not pip).

## Prerequisites

- [uv](https://docs.astral.sh/uv/getting-started/installation/)
- Docker (for Postgres)
- Firebase **Admin** service account JSON (server-only; not `front/` `google-services.json` or `firebase_options.dart`)

## Local setup

```bash
cd core
cp .env.example .env
# Edit .env; download Admin key (Firebase Console → Service accounts → Generate new private key)
# → save as firebase-service-account.json (project fbxfirebase — must match Flutter/Next, not jntest/fbxbase)

uv sync --group dev          # app + pytest
uv sync --group auth         # add firebase-admin (production / real JWT)

uv run alembic upgrade head
uv run uvicorn apps.fbx_api.main:app --reload --host 0.0.0.0 --port 8000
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

Tests use `X-Test-Uid` headers (`AUTH_ALLOW_TEST_HEADER=true`) — no Firebase required.

## Dependency groups

| Group | Purpose |
|-------|---------|
| (default) | FastAPI, SQLAlchemy, Postgres driver |
| `auth` | `firebase-admin` for JWT verification |
| `dev` | pytest, httpx |

```bash
uv sync --group dev --group auth   # full local API with Firebase
```

## Partner event API

Requires `role=partner` on user (set in DB or future admin). Create events with `POST /v1/events` and a valid Bearer token or test headers.

## Internationalization (Phase 1)

After migration `002`:

```bash
uv run alembic upgrade head
```

| Endpoint | Purpose |
|----------|---------|
| `GET /v1/i18n/languages` | Public list of supported locales (from code constant) |
| `GET /v1/users/me` | Includes `preferred_locale` |
| `PATCH /v1/users/me` | Set `preferred_locale` to `en`, `de`, `fr`, `it`, or `es` |

Phase 2 adds DB-backed language catalog and CMS for legal/marketing content. See [`front/concepts/i18n.md`](../front/concepts/i18n.md).

## Subscriptions & businesses (migration `003`)

```bash
uv run alembic upgrade head
```

Pricing: **Partner $39/mo**, **each business $49/mo** (max 3 businesses per Partner). See [`front/concepts/subscriptions.md`](../front/concepts/subscriptions.md).

| Tag | Endpoints |
|-----|-----------|
| `platform` | `GET /v1/platform/subscription`, `POST /v1/platform/checkout`, `POST /v1/platform/portal` |
| `businesses` | CRUD `/v1/businesses`, checkout, plans, members, requests, Connect |
| `memberships` | `GET /v1/memberships/mine` |
| `webhooks` | `POST /v1/webhooks/stripe` |
| `payments` | `POST /v1/payments/intent` (mobile PaymentSheet; secret stays on server) |

List responses use `{ items, total, limit, offset }`. Stripe keys optional in dev (stub checkout URLs).
