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

## Local stack

Each app keeps its own `docker-compose.yml`. From the repo root you can also start the API stack together:

```bash
# Core API + Postgres (port 8000)
cd apps/core && cp .env.example .env && docker compose up --build

# Payments API (port 8001) — separate terminal
cd apps/api && docker compose up --build

# Web (Node, port 3000)
cd apps/web && npm install && npm run dev
```

Root orchestrator (Postgres + core + payments):

```bash
docker compose up --build
```

## Out of scope here

- `functionalbox/front` (Flutter) — archive after cutover
- usablebox — separate product; may mirror this layout later
