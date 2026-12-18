# Contabo deploy (fbx monorepo)

Deploy unit: **root** `docker compose` (postgres + core + payments + web), with
`docker-compose.deploy.yml` (no uvicorn `--reload`, production CORS / public URLs).

Branch policy:

| Script | Git branch | Typical public hostnames (documented) |
| --- | --- | --- |
| `deploy/deploy-staging.sh` | `test` | `staging.functionalbox.net`, `api-staging.functionalbox.net` |
| `deploy/deploy-prod.sh` | `main` | `functionalbox.com`, `api.functionalbox.com` |

Do not invent Contabo IPs here — set them in `deploy/env.*.local` (gitignored).

## Prerequisites on Contabo

- Docker Engine + Compose plugin
- Git clone of `https://github.com/fbxjnotaro/fbx.git`
- Secrets **on disk** (never in git):

| File | Purpose |
| --- | --- |
| `apps/core/.env` | `DATABASE_URL`, Stripe, etc. |
| `apps/core/firebase-service-account.json` | Firebase Admin |
| `apps/web/.env.local` | `NEXT_PUBLIC_FIREBASE_*` for the web image build |

Copy examples:

```bash
cp apps/core/.env.example apps/core/.env
cp apps/web/.env.example apps/web/.env.local
# place real firebase-service-account.json next to apps/core/
cp deploy/env.staging.example deploy/env.staging.local   # staging
cp deploy/env.prod.example deploy/env.prod.local         # prod
```

## Run on Contabo (recommended)

```bash
cd /path/to/fbx          # your FBX_DEPLOY_PATH
git fetch origin && git checkout test && git pull --ff-only origin test

./deploy/deploy-staging.sh --help
./deploy/deploy-staging.sh
```

Production:

```bash
git checkout main && git pull --ff-only origin main
./deploy/deploy-prod.sh
```

Useful flags:

```bash
./deploy/deploy-staging.sh --dry-run
./deploy/deploy-staging.sh --skip-pull      # compose only
./deploy/deploy-staging.sh --skip-build     # up -d only
```

## Run from a laptop via SSH

```bash
# deploy/env.staging.local on the laptop:
#   FBX_SSH_HOST=…
#   FBX_SSH_USER=…
#   FBX_SSH_KEY=~/.ssh/…
#   FBX_SSH_KNOWN_HOSTS=~/.ssh/…   # verified keys; prefer over ssh-keyscan
#   FBX_DEPLOY_PATH=/var/www/fbx-staging

./deploy/deploy-staging.sh --remote
./deploy/deploy-prod.sh --remote
```

The remote clone must already contain the same `./deploy/*.sh` scripts (pull `dev`/`test`/`main` first).

## What the script does

1. Optionally `git fetch` + checkout the environment branch + `pull --ff-only`
2. Verifies secret files exist
3. `docker compose -f docker-compose.yml -f docker-compose.deploy.yml build --pull`
4. `docker compose … up -d`
5. Health check (`FBX_HEALTH_URL` or local `http://127.0.0.1:8000/health`)

Core still uses **uv** with `--frozen --no-sync` (same convention as local compose).

## GitHub Actions (optional later)

Legacy web-only Contabo workflows used secrets such as `STAGING_SSH_*` /
`STAGING_DEPLOY_PATH`. Those names remain valid references if you wire Actions
later; these bash scripts are the Contabo ops entrypoint for the monorepo stack.

## Recovery

```bash
cd "$FBX_DEPLOY_PATH"
git log --oneline -10
git checkout <known-good-sha>
./deploy/deploy-staging.sh --skip-pull   # or deploy-prod.sh
```

Keep Docker volume backups for Postgres separately (`docker volume` / Contabo snapshots).
