# FBX Core Platform — Phase 1

Phase 1 delivers **FBX Core** (FastAPI + PostgreSQL + Docker + **uv**), **Next.js marketing** (`web/`), and docs. No CSV import, no Firestore migration. Flexboard shell work is tracked in [flexboard_migration.md](./flexboard_migration.md).

## Repositories

| Path | Role |
|------|------|
| [`core/`](../../core/) | API (`fbx_api`) + reusable package (`fbx_platform`) |
| [`web/`](../../web/) | Next.js landing + Firebase auth |
| [`front/`](..) | Flutter app (unchanged data layer in Phase 1) |

## Domains (target)

| Host | Service |
|------|---------|
| `functionalbox.com` | Next (`web/`) |
| `app.functionalbox.com` | Flutter web |
| `api.functionalbox.com` | Core (`core/`) |

Local: Next `:3000`, Flutter `:8080`, API `:8000`.

## Run locally

### Core (uv + Docker)

```bash
cd core
cp .env.example .env
uv sync --group dev --group auth   # optional: auth for real Firebase JWT
docker compose up --build        # Postgres + API + migrations
# Or without Docker for DB only:
docker compose up postgres -d
uv run alembic upgrade head
uv run uvicorn apps.fbx_api.main:app --reload --port 8000
```

- Health: http://localhost:8000/health  
- OpenAPI: http://localhost:8000/docs  

**Tests:** `uv run pytest` (uses `X-Test-Uid` headers; no Firebase required).

### Marketing (Next)

```bash
cd web
cp .env.example .env.local
npm install
npm run dev
```

## Firebase checklist

1. **Authorized domains:** `functionalbox.com`, `localhost`, `app.functionalbox.com`
2. **OAuth redirect URIs** (Google): Vercel URL + `http://localhost:3000`
3. **Service account** for Core (required for login handoff) — **not** the same files as Flutter:

   | In `front/` (Flutter / web clients) | For `core/` (server Admin SDK) |
   |-------------------------------------|--------------------------------|
   | `lib/firebase_options.dart` | `firebase-service-account.json` |
   | `android/app/google-services.json` | Download once from Firebase Console |
   | `macos/GoogleService-Info.plist` | Never put Admin keys inside the Flutter app |
   | `web/index.html` OAuth client id | Used only to verify tokens + mint custom tokens |

   Same **project** (`fbxfirebase`), different **credential type**. Flutter never includes the Admin private key (by design).

   Setup:
   - [Firebase Console](https://console.firebase.google.com) → **fbxfirebase** → Project settings → **Service accounts** → **Generate new private key**
   - Save as `core/firebase-service-account.json` (gitignored; do not commit)
   - `core/.env`: `GOOGLE_APPLICATION_CREDENTIALS=./firebase-service-account.json`
   - `cd core && uv sync --group auth` then restart API
4. **Same project** as Flutter (`fbxfirebase`) — see [`front/lib/firebase_options.dart`](../lib/firebase_options.dart)

## Auth flow

1. User signs up / logs in on Next (Firebase Web SDK). **Email/password:** Firebase sends a verification email; user must confirm before app handoff (`/verify-email` for the link; “check your email” screen on login/signup). **Google:** no extra step (`emailVerified` from Firebase). Password reset: `/forgot-password` → email link → `/reset-password` (no Core API).
2. After verified login → redirect to `NEXT_PUBLIC_APP_URL` (Flutter web, e.g. `http://localhost:8080/` → `/dashboard` shows a signed-in **app home** placeholder until the full dashboard ships).
3. Flutter web **auth gate** (`PreLoginEntryScreen` at `/`) waits for Firebase Auth, then `/dashboard`; if no session, sends user back to marketing `/login`.
4. **Mobile/tablet** use Flutter `FbxFlexboardAuthScreen` at `/welcome` (native Google via `google_sign_in`, not GIS web button).
5. **Cross-origin handoff:** Next calls Core `POST /v1/auth/custom-token` with the Firebase ID token, then redirects to Flutter `/dashboard?fbx_token=<custom_token>`; Flutter runs `signInWithCustomToken` and shows **App home** at `/dashboard`. Core returns **403 `email_not_verified`** if the token is from email/password and `email_verified` is false. Requires Core API running locally (`docker compose up` or `uvicorn` on `:8000`) and `NEXT_PUBLIC_API_URL` in `web/.env.local`.
6. Core API verifies Bearer JWT (`Authorization: Bearer <idToken>`) or dev headers:
   - `X-Test-Uid`, `X-Test-Email`, `X-Test-Name` when `AUTH_ALLOW_TEST_HEADER=true`

## API (v1)

| Method | Path | Notes |
|--------|------|-------|
| GET | `/health` | DB ping |
| GET | `/v1/users/me` | Upsert user; includes `platform_subscription`, `owned_businesses_count` |
| PATCH | `/v1/users/me` | Profile |
| GET/POST/PATCH/DELETE | `/v1/events` | Partner creates events |
| GET/POST/PATCH/DELETE | `/v1/businesses` | Partner-owned businesses (max 3) |
| POST | `/v1/businesses/{id}/checkout` | $49/mo business entity |
| GET/POST/PATCH/DELETE | `/v1/businesses/{id}/plans` | Sellable plans (max 3) |
| GET/POST | `/v1/businesses/{id}/requests` | Join requests |
| GET/POST/DELETE | `/v1/businesses/{id}/members` | Memberships |
| GET | `/v1/memberships/mine` | Subscriptions I joined |
| GET/POST | `/v1/platform/subscription`, `/checkout`, `/portal` | Partner $39/mo |
| POST | `/v1/webhooks/stripe` | Stripe webhooks |

See [subscriptions.md](./subscriptions.md). Set `users.role = partner` via platform checkout webhook or Stripe test flow.

## Deploy

### Core API

- Build image from `core/Dockerfile` (`uv sync --frozen --group auth`).
- Run on any container host (Fly.io, Railway, ECS, etc.).
- Managed Postgres (Neon, RDS); set `DATABASE_URL`.
- **CORS_ORIGINS:** `https://functionalbox.com,https://app.functionalbox.com,http://localhost:3000,http://localhost:8080`

### Web

- Vercel: see [`web/README.md`](../../web/README.md).

## Out of scope (Phase 1)

- CSV bulk event import
- Firestore cutover
- Recommendation engine (`GET /events/nearby`)
- Stripe on server — **done** (Core checkout + webhooks; see subscriptions.md)
- Redis
- Flexboard shell merge — **in progress**, see [flexboard_migration.md](./flexboard_migration.md)

## Phase 2 preview

- Wire Flutter calendar to Core
- Partner role management UI
- CSV import per [calendar_feature.md](./calendar_feature.md)
