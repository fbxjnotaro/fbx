# fbx monorepo

Short name **fbx** (Functional Box). Do not confuse with fbox.ai.

## Layout

| Path | Role |
| --- | --- |
| `apps/web` | Next.js product UI |
| `apps/core` | FastAPI + PostgreSQL primary API |
| `apps/api` | Stripe / payments FastAPI |
| `apps/mobile` | Capacitor shell (stub) |
| `apps/desktop` | Tauri shell (stub) |
| `crawler/` | Event spider that writes importer CSV batches (#44) |
| `concepts/` | Product concept docs |
| `design/` | Design notes and Map Home artifacts |
| `packages/` | Shared libraries (empty until needed) |

Flutter (`functionalbox/front`) is intentionally out of this repo.

## Ports

- `apps/web` → 3000  
- `apps/core` → 8000 (Postgres 5432)  
- `apps/api` → 8001  

Root `docker compose up --build` starts all of them. Core’s image is API-only; it does not embed the Next app.

## Branching

Work on `dev`. After approval and testing, promote to `test`. Production is a PR `test` → `main`. Feature PRs target `dev`, not `main`.

## Agent notes

- Next.js rules for the web app live in `apps/web/AGENTS.md` (breaking Next 16 APIs).
- Prefer per-app `docker-compose.yml`. Root compose orchestrates Postgres + core + payments.
- Tracking epic: GitHub issue #1.
- Aplique o princípio [Mínimo viável escalável (MVSP)](.cursor/rules/minimum-viable-scalable.mdc) em todos os apps, packages e demais entregas, também ao delegar trabalho a subagentes. Preserve as instruções específicas de cada diretório.
