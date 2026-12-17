# Functional Box — Marketing site (Next.js)

Public site for **functionalbox.com**: landing, Firebase auth, legal pages. Logged-in product runs on the Flutter app (`NEXT_PUBLIC_APP_URL`).

Logo assets are copied from [`front/assets/images/logo/`](../front/assets/images/logo/) (`white.svg` / `white.png` on the gradient background).

Favicon: [`functionalbox.com/static/img/favicon.png`](https://functionalbox.com/static/img/favicon.png) → `public/favicon.png` (32×32).

Background doodle pattern: [`front/assets/images/bg1.png`](../front/assets/images/bg1.png) → `public/bg1.png`.

## Setup

```bash
cd web
cp .env.example .env.local
# Fill NEXT_PUBLIC_FIREBASE_* from front/lib/firebase_options.dart (web)
npm install
npm run dev
```

Open http://localhost:3000

## Environment

| Variable | Purpose |
|----------|---------|
| `NEXT_PUBLIC_FIREBASE_*` | Firebase Web SDK (project `fbxfirebase`) |
| `NEXT_PUBLIC_APP_URL` | Redirect after login (e.g. `http://localhost:8080` or `https://app.functionalbox.com`) |
| `NEXT_PUBLIC_API_URL` | Optional Core API link |

## Deploy (Vercel)

1. Import `web/` as a Vercel project (root directory: `web`).
2. Set environment variables from `.env.example`.
3. Point `functionalbox.com` DNS to Vercel.
4. In **Firebase Console → Authentication → Settings → Authorized domains**, add:
   - `functionalbox.com`
   - `localhost` (dev)
5. Enable Email/Password and Google sign-in providers to match Flutter.

## CI/CD - Automated Deployment

The project uses GitHub Actions for automated deployment with a three-tier branching strategy:

```
dev (daily work) → test (staging) → main (production)
```

### Branch Flow

1. **`dev`** - Development branch for daily work
2. **`test`** - Triggers automated deployment to Hidora staging
3. **`main`** - Triggers deployment to production

### Workflows

**Staging Deployment** (`.github/workflows/deploy-staging.yml`)
- **Trigger:** Push to `test` branch
- **Process:**
  1. Builds Next.js app (`npm run build`)
  2. Packages deployment with `.next/`, `public/`, dependencies
  3. Deploys to Hidora staging server via SSH/SCP
  4. Restarts PM2 process

**Production Deployment** (`.github/workflows/deploy-production.yml`)
- **Trigger:** Push to `main` branch
- **Process:**
  1. Builds Next.js app for production
  2. Packages deployment
  3. Deploys to production server via SSH/SCP
  4. Restarts PM2 process

### Quick Deploy

**Deploy to staging:**
```bash
git checkout test
git merge dev
git push origin test
# → Builds and deploys to staging
```

**Deploy to production:**
```bash
git checkout main
git merge test
git push origin main
# → Builds and deploys to production
```

### Required GitHub Secrets

Configure these in **Settings → Secrets and variables → Actions**:

#### Staging (Hidora)
- `STAGING_SSH_PRIVATE_KEY` - SSH private key for Hidora staging server
- `STAGING_SERVER_HOST` - Staging server hostname/IP
- `STAGING_SERVER_USER` - SSH username for staging
- `STAGING_SERVER_PORT` - SSH port (optional, defaults to 22)
- `STAGING_DEPLOY_PATH` - Deployment directory path on server

#### Production
- `PRODUCTION_SSH_PRIVATE_KEY` - SSH private key for production server
- `PRODUCTION_SERVER_HOST` - Production server hostname/IP
- `PRODUCTION_SERVER_USER` - SSH username for production
- `PRODUCTION_SERVER_PORT` - SSH port (optional, defaults to 22)
- `PRODUCTION_DEPLOY_PATH` - Deployment directory path on server

### SSH Key Setup

```bash
# Generate SSH keys for GitHub Actions
ssh-keygen -t ed25519 -C "github-actions-staging"
ssh-keygen -t ed25519 -C "github-actions-production"

# Copy public keys to servers
ssh-copy-id -i ~/.ssh/staging_key.pub user@staging-server
ssh-copy-id -i ~/.ssh/production_key.pub user@production-server

# Add private keys to GitHub Secrets
# (copy the content of staging_key and production_key)
```

### Deployment Requirements

- **PM2** must be installed on the target servers for process management
- Server must have **Node.js 20+** and **npm** installed
- Deployment user must have write permissions to `DEPLOY_PATH`
- Backups: Staging keeps last 5 deployments, Production keeps last 10

---

## CORS

Core API must allow `https://functionalbox.com` in `CORS_ORIGINS` when the marketing site calls the API (Phase 2).

## Internationalization (Phase 1)

Supported locales: **en**, **de**, **fr**, **it**, **es** (default **en**).

- **Detection:** `Accept-Language` on first visit; **`NEXT_LOCALE` cookie** overrides on return (language switcher in header).
- **URLs unchanged:** `/`, `/signup`, etc. (no `/de/` prefix in Phase 1).
- **Messages:** [`messages/en.json`](messages/en.json) is the source of truth; other locale files merge on top with English fallback.
- **Legal pages:** English only in Phase 1 ([`src/content/legal-loader.ts`](src/content/legal-loader.ts)).

See [`front/concepts/i18n.md`](../front/concepts/i18n.md) for the full roadmap (Core CMS, URL prefixes, Flutter ARB).
