# Functional Box — Web (Next.js)

Public site and authenticated product shell for **fbx**: landing, Core session auth, Map Home, organizer tools.

## Setup

```bash
cd apps/web
cp .env.example .env.local
npm install
# Core must be running on :8000 (or set API_INTERNAL_URL)
npm run dev
```

Open http://localhost:3000

## Environment

`.env.local` is for local dev only. On Contabo, the web image bakes its URLs from `FBX_*` build args. See [deploy/README.md](../../deploy/README.md).

| Variable | Purpose |
|----------|---------|
| `API_INTERNAL_URL` | Where Next rewrites `/v1/*` (default `http://localhost:8000`) |
| `NEXT_PUBLIC_SITE_URL` | Canonical site URL |
| `NEXT_PUBLIC_APP_URL` | App URL used in links |
| `NEXT_PUBLIC_ALLOW_DEV_PREVIEW` | Local/demo only: guest preview of the pages under Events and Dashboard. The map is open to visitors everywhere |

Auth uses an HttpOnly `fbx_session` cookie from Core. The browser always calls same-origin `/v1/...` so the cookie stays first-party.

## Branch flow

```
dev (daily work) → test (staging) → main (production)
```
