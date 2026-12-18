# fbx

Functional Box monorepo. Short name **fbx** (not fbox.ai).

Flutter stays out of this repo. The product surface is Next.js (`apps/web`) on FastAPI + Postgres (`apps/core`), with a payments FastAPI service (`apps/api`).

## Product surface (web)

- **Public landing** stays at `/` (marketing, login/signup entry).
- **After auth**, home is **Map Home** at `/explore` (not the old dashboard-as-home).
- **`/dashboard`** remains a secondary authenticated screen.
- Discovery events come from **Postgres via `apps/core`** (`GET /v1/events/search`). Demo events are only a local-dev fallback when Core is empty or unreachable.

## Layout

```
apps/
  web/       Next.js product UI
  core/      FastAPI + PostgreSQL (primary API)
  api/       Stripe / payments FastAPI
  mobile/    Capacitor shell (later)
  desktop/   Tauri shell (later)
packages/    Shared libraries (later: api-client, offline)
concepts/    Product concepts (migrated from legacy front)
design/      Design notes and Map Home artifacts
```

Tracking issue: [#1 Migrate Functional Box into fbx monorepo](https://github.com/fbxjnotaro/fbx/issues/1)

## Branching

```
feature → PR → dev → (approved + tested) → test → PR → main
```

| Branch | Role |
| --- | --- |
| `dev` | Day-to-day integration. Open feature PRs against `dev`. |
| `test` | Staging after approval/testing on `dev`. |
| `main` | Production. Only via PR from `test`. |

Bootstrap landed on `main` once; from here on, all new work starts from `dev`.

## Ports

| Service | Path | Host port | Notes |
| --- | --- | --- | --- |
| Web (Next.js) | `apps/web` | **3000** | Landing + Map Home |
| Core API | `apps/core` | **8000** | FastAPI + Alembic (uv) |
| Payments API | `apps/api` | **8001** | Stripe FastAPI |
| Postgres | (compose) | **5432** | Used by core |

`apps/core` **does not** contain the web app. Web is a separate image/service.

## Local stack

Full stack from the repo root (Postgres + core + payments + web):

```bash
# Place real Firebase Admin JSON at apps/core/firebase-service-account.json
# Optional: apps/web/.env.local with NEXT_PUBLIC_FIREBASE_*
docker compose up --build
```

- Web: http://localhost:3000  
- Core docs/health: http://localhost:8000/docs · http://localhost:8000/health  
- Payments: http://localhost:8001  

Per-app compose still works when you only need one service:

```bash
cd apps/core && docker compose up --build   # postgres + core only
cd apps/web && npm run dev                  # Next in dev mode against core :8000
```

## Contabo deploy

Full-stack Contabo scripts live under `deploy/`:

```bash
./deploy/deploy-staging.sh --help   # branch test
./deploy/deploy-prod.sh --help      # branch main
```

See [deploy/README.md](deploy/README.md). Secrets stay in `apps/core/.env`,
`apps/core/firebase-service-account.json`, and `apps/web/.env.local` on the server.

## Out of scope here

- `functionalbox/front` (Flutter) — archive after cutover
- usablebox — separate product; may mirror this layout later
