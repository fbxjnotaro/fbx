# Monorepo bootstrap decisions

Issue: [#1](https://github.com/fbxjnotaro/fbx/issues/1)

| Decision | Choice | Why |
| --- | --- | --- |
| Repo name | `fbxjnotaro/fbx` | Product short name fbx; avoid fbox.ai collision |
| Flutter | Excluded | Product moving to Next; front archives after cutover |
| First imports | `web`, `core`, `api` + `concepts/` + `design/` | Smallest set that runs the product |
| History | Tree copy, not filter-repo | Land structure first; history rewrite can follow |
| Compose | Per-app + root orchestrator | User asked for compose per project; root for one-command API stack |
| Payments image | `requirements.runtime.txt` | Legacy `requirements.txt` pulls broken/optional ML stacks |
| Mobile/desktop | README stubs only | Capacitor/Tauri after web+core stable |
| usablebox | Out of repo | Same pattern later; not this monorepo |

## Verification for this PR

- [x] Issue #1 exists
- [x] `concepts/` and `design/` present at repo root
- [x] `apps/web`, `apps/core`, `apps/api` trees present without secrets
- [x] `apps/web` `npm ci && npm run build` (passed on agent VM)
- [ ] `apps/core` docker compose health (needs Firebase SA; Docker not on this VM)
- [ ] `apps/api` docker compose build (Docker not on this VM)
