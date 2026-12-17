# Monorepo bootstrap decisions

Issue: [#1](https://github.com/fbxjnotaro/fbx/issues/1)
PR: [#2](https://github.com/fbxjnotaro/fbx/pull/2)

| Decision | Choice | Why |
| --- | --- | --- |
| Repo name | `fbxjnotaro/fbx` | Product short name fbx; avoid fbox.ai collision |
| Flutter | Excluded | Product moving to Next; front archives after cutover |
| First imports | `web`, `core`, `api` + `concepts/` + `design/` | Smallest set that runs the product |
| History | Tree copy, not filter-repo | Land structure first; history rewrite can follow |
| Compose | Per-app + root orchestrator | Compose per project; root for one-command API stack |
| Payments image | `requirements.runtime.txt` | Legacy `requirements.txt` pulls broken/optional ML stacks |
| Mobile/desktop | README stubs only | Capacitor/Tauri after web+core stable |
| usablebox | Out of repo | Same pattern later; not this monorepo |
| Deploy workflows | Root + `workflow_dispatch` | Nested `apps/web/.github` never runs; avoid auto-deploy before cutover |
| Branching | `dev` → `test` → `main` | Feature PRs to `dev`; promote when approved/tested; production via `test`→`main` PR |

## Verification for this PR

- [x] Issue #1 exists
- [x] `concepts/` and `design/` present at repo root
- [x] `apps/web`, `apps/core`, `apps/api` trees present without secrets
- [x] `apps/web` `npm ci && npm run build` (passed on agent VM)
- [x] `apps/core` `alembic upgrade` + `GET /health` → `{"status":"ok","database":"ok"}` on local Postgres
- [x] `apps/api` imports FastAPI app with `requirements.runtime.txt`
- [x] Root CI green on GitHub Actions (PR #2: Web build + Core tests)
- [ ] Docker Compose images (Docker not installed on this VM)
