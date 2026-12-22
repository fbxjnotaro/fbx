# Contabo deploy (fbx monorepo)

Deploy unit: **root** `docker compose` (postgres + core + payments + web), with
`docker-compose.deploy.yml` (no uvicorn `--reload`, production CORS / public URLs).

Branch policy:

| Script | Git branch | Typical public hostnames (documented) |
| --- | --- | --- |
| `deploy/deploy-staging.sh` | `test` | `staging.functionalbox.com`, `api-staging.functionalbox.com` |
| `deploy/deploy-prod.sh` | `main` | `functionalbox.com`, `api.functionalbox.com` |

Do not invent Contabo IPs here — set them in `deploy/env.*.local` (gitignored).

## Prerequisites on Contabo

- Docker Engine + Compose plugin
- Git clone of `https://github.com/fbxjnotaro/fbx.git`
- `apps/core/.env` and `deploy/env.*.local` **on disk** (never in git)

## Where each env setting lives

| Setting | Contabo home | Not here |
| --- | --- | --- |
| `RESEND_API_KEY`, `EMAIL_FROM` (deploy fails if empty), `GOOGLE_CLIENT_ID`, `GOOGLE_CLIENT_SECRET`, Stripe, session lifetimes, rate limits | `apps/core/.env` | `deploy/env.*.local` |
| Every `FBX_*` knob (SSH target, deploy path, web URL, CORS, health URL) | `deploy/env.*.local` | `apps/core/.env` |
| `SESSION_COOKIE_SECURE`, `AUTH_ALLOW_TEST_HEADER`, `PUBLIC_WEB_URL`, `CORS_ORIGINS` | `docker-compose.deploy.yml`, which reads `FBX_*` for URL and CORS | `apps/core/.env` |
| `DATABASE_URL` | `docker-compose.yml` | `apps/core/.env` |
| Web site URL, `/v1` rewrite target | Web image build args in `docker-compose.deploy.yml`, from `FBX_*` | `apps/web/.env.local` |
| Payments service settings | `apps/api/.env` (optional) | `apps/core/.env` |

Contabo always runs both files: `docker compose -f docker-compose.yml -f docker-compose.deploy.yml`.
The deploy scripts pass both. For cookie, test header, URL, and CORS, `docker-compose.deploy.yml` wins over `apps/core/.env`.

`apps/web/.env.local` is for local dev only. The web image bakes its URLs at build time from `FBX_*`,
so redeploy after you change `FBX_PUBLIC_WEB_URL`.

Copy examples:

```bash
cp apps/core/.env.example apps/core/.env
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
2. Checks that `apps/core/.env` sets `RESEND_API_KEY` and `EMAIL_FROM`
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
