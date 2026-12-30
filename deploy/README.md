# Contabo deploy (fbx monorepo)

Deploy unit: **root** `docker compose` (postgres + core + payments + web), with
`docker-compose.deploy.yml` (no uvicorn `--reload`, production CORS / public URLs).

Branch policy:

| Script | Git branch | Typical public hostnames (documented) |
| --- | --- | --- |
| `deploy/deploy-staging.sh` | `test` | `staging.functionalbox.com`, `api-staging.functionalbox.com` |
| `deploy/deploy-prod.sh` | `main` | `functionalbox.com`, `api.functionalbox.com` |

`./deploy/check-plus.sh`, run on the server, compares the fbx Plus settings with Stripe (keys, prices, webhook events). It only reads.

Do not invent Contabo IPs here — set them in `deploy/env.*.local` (gitignored).

## Prerequisites on Contabo

- Docker Engine + Compose plugin
- Git clone of `https://github.com/fbxjnotaro/fbx.git`
- `apps/core/.env` and `deploy/env.*.local` **on disk** (never in git)

## Where each env setting lives

| Setting | Contabo home | Not here |
| --- | --- | --- |
| `RESEND_API_KEY`, `EMAIL_FROM` (deploy fails if empty), `GOOGLE_CLIENT_ID`, `GOOGLE_CLIENT_SECRET`, Stripe (deploy fails with `STRIPE_SECRET_KEY` but no `STRIPE_WEBHOOK_SECRET`), `SECOND_FACTOR_KEY` (empty: seller area closed; keep a backup), session lifetimes, rate limits | `apps/core/.env` | `deploy/env.*.local` |
| Every `FBX_*` knob (SSH target, deploy path, web URL, CORS, health URL) | `deploy/env.*.local` | `apps/core/.env` |
| `SESSION_COOKIE_SECURE`, `AUTH_ALLOW_TEST_HEADER`, `SIMULATE_PAYMENTS`, `PUBLIC_WEB_URL`, `CORS_ORIGINS` | `docker-compose.deploy.yml`, which reads `FBX_*` for URL and CORS | `apps/core/.env` |
| `DATABASE_URL` | `docker-compose.yml` | `apps/core/.env` |
| Web site URL, `/v1` rewrite target | Web image build args in `docker-compose.deploy.yml`, from `FBX_*` | `apps/web/.env.local` |
| Payments service settings | `apps/api/.env` (optional) | `apps/core/.env` |

Contabo always runs both files: `docker compose -f docker-compose.yml -f docker-compose.deploy.yml`.
The deploy scripts pass both. For cookie, test header, simulated payments, URL, and CORS, `docker-compose.deploy.yml` wins over `apps/core/.env`.
`docker-compose.override.yml` holds the local host ports and is never loaded on Contabo.

## Host ports and nginx

Staging and prod run on the same Contabo host, so each stack publishes its own ports, on `127.0.0.1` only.
Postgres is not published; core reaches it on the compose network.

| Stack | Web (`FBX_WEB_PORT`) | Core (`FBX_CORE_PORT`) | Payments (`FBX_PAYMENTS_PORT`) |
| --- | --- | --- | --- |
| `fbx-staging` | `127.0.0.1:3000` | `127.0.0.1:8000` | `127.0.0.1:8001` |
| `fbx-prod` | `127.0.0.1:3100` | `127.0.0.1:8100` | `127.0.0.1:8101` |

nginx proxies each hostname to its web port, for example `proxy_pass http://127.0.0.1:3100;` for
`functionalbox.com` and `www.functionalbox.com`. The web app forwards `/v1` to core inside the compose network.
Override a port in `deploy/env.*.local` when another service on the host already uses it.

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
2. Checks that `apps/core/.env` sets `RESEND_API_KEY` and `EMAIL_FROM`. With `STRIPE_SECRET_KEY` set, it also needs `STRIPE_WEBHOOK_SECRET`; the example value is always refused
3. `docker compose -f docker-compose.yml -f docker-compose.deploy.yml build --pull`
4. `docker compose … up -d`
5. Health check (`FBX_HEALTH_URL` or local `http://127.0.0.1:$FBX_CORE_PORT/health`)

Core still uses **uv** with `--frozen --no-sync` (same convention as local compose).

## GitHub Actions (automatic CD)

CI stays in `.github/workflows/ci.yml`. It does not deploy.

`.github/workflows/cd.yml` runs on push to `test` or `main`. It waits until
the CI workflow for that commit and branch succeeds, then SSH to Contabo and
runs the same scripts as a manual deploy:

| Push | CI gate | Remote command | Public site |
| --- | --- | --- | --- |
| `test` | Web build, Core tests, and Crawler tests when that job exists on the branch | `./deploy/deploy-staging.sh` | `https://staging.functionalbox.com` |
| `main` | same CI workflow on `main` | compose stop + down on `STAGING_DEPLOY_PATH`, then `./deploy/deploy-prod.sh` | `https://functionalbox.com` |

A failed or cancelled CI run skips the deploy. The workflow does not run on
`dev` or on pull requests.

GitHub Actions secrets (values stay in GitHub, never in git):

| Secret | Staging | Production |
| --- | --- | --- |
| SSH private key | `STAGING_SSH_PRIVATE_KEY` | `PRODUCTION_SSH_PRIVATE_KEY` |
| Host | `STAGING_SERVER_HOST` | `PRODUCTION_SERVER_HOST` |
| User | `STAGING_SERVER_USER` | `PRODUCTION_SERVER_USER` |
| Port (optional, default 22) | `STAGING_SERVER_PORT` | `PRODUCTION_SERVER_PORT` |
| Clone path on Contabo | `STAGING_DEPLOY_PATH` | `PRODUCTION_DEPLOY_PATH` |

The `main` CD job also reads `STAGING_DEPLOY_PATH`. Before `deploy-prod.sh`,
it runs `docker compose stop` and `docker compose down` on the staging project
`fbx-staging`. Staging stays down until the next `test` CD.

The Contabo clone at that path must already hold `apps/core/.env` and
`deploy/env.staging.local` or `deploy/env.prod.local`. The remote script still
does `git fetch` / `checkout` / `pull --ff-only` of `test` or `main`.

Manual `./deploy/deploy-staging.sh` and `./deploy/deploy-prod.sh` remain valid.

The older `deploy-web-*.yml` workflows stay `workflow_dispatch` and publish only
the web app over pm2. They are not the Contabo stack path.

## Recovery

```bash
cd "$FBX_DEPLOY_PATH"
git log --oneline -10
git checkout <known-good-sha>
./deploy/deploy-staging.sh --skip-pull   # or deploy-prod.sh
```

To undo damage to the data, see Backups.

## Backups

`deploy/backup.sh` copies production to Backblaze B2 with restic every night at 03:17 server time, encrypted on the server. A copy holds the database, `apps/core/.env`, `apps/api/.env` and `deploy/env.prod.local`. fbx keeps no uploaded files on disk. Staging is not copied.

Once, as root in the production clone:

```bash
sudo ./deploy/backup.sh setup
```

It asks for a Backblaze application key (Read and Write, limited to the fbx bucket) and an e-mail for failures, checks the bucket, makes the first copy and writes `/etc/cron.d/fbx-backup`. The bucket must be Private, with Lifecycle Settings on "Keep only the last version of the file": restic only hides expired files there, and this rule deletes them a day later. Keep Object Lock off.

**It shows the backup password once. Keep it outside the server. Without it no copy can be opened.**

| | |
| --- | --- |
| Settings, with the keys | `/etc/fbx/backup.env` |
| How long copies stay | `BACKUP_KEEP_DAYS` there, 30 by default, 89 at most. /privacy states it, so change both |
| Last result | `/var/lib/fbx-backup/last-run.log` |
| See the copies | `sudo ./deploy/backup.sh list` |
| Prove that a copy restores, without touching production | `sudo ./deploy/backup.sh test [ID]` (every nightly run does it too) |
| Go back to a copy | `sudo ./deploy/backup.sh restore [ID]` |

`restore` stops the site, saves the present state as a copy tagged `before-restore`, and prepares the old data beside the live database. It swaps them only when everything worked. Accounts closed since the copy are deleted again (`concepts/account-closure.md`). Payments made since the copy exist only at Stripe and must be compared by hand.

**New server:** clone `main`, run `setup` and type the backup password when it asks. It brings the `.env` files back. Then run `deploy-prod.sh`, `backup.sh restore` and `backup.sh setup` again for the cron.

Limits: up to a day of data can be lost. The failure e-mail goes through core and Resend, so nothing arrives when core is down or cron does not run at all. The key on the server can delete the copies, so whoever takes over the server can too.
