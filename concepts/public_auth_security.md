# Public auth security (Phase 1)

Hardening for marketing-site auth (`web/`), Core handoff (`core/`), and native Flutter forms (`/welcome`).

## Implemented

| Layer | What |
|-------|------|
| **Core** | Sliding-window rate limit on `POST /v1/auth/custom-token` (`AUTH_CUSTOM_TOKEN_RATE_LIMIT`, default 30/min per IP) |
| **Web** | Cloudflare Turnstile on login, signup, forgot/reset password; server verify at `/api/auth/verify-turnstile` |
| **Web** | Honeypot field + 800ms submit debounce on public forms |
| **Web** | Signup: no `fetchSignInMethodsForEmail` pre-check (reduces email enumeration) |
| **Web + mobile** | Firebase **email verification** for password signups before app access / custom-token handoff |
| **Core** | `POST /v1/auth/custom-token` rejects unverified email/password tokens (`403 email_not_verified`) |
| **Web** | Forgot password: generic success copy even when Firebase returns unknown email |
| **Flutter mobile** | Honeypot + submit debounce on login/register forms |

## Local development

1. **Turnstile** — Default test site/secret keys work without a Cloudflare account. To skip: `NEXT_PUBLIC_TURNSTILE_DISABLED=true` in `web/.env.local`.
2. **Core** — `firebase-service-account.json` + `NEXT_PUBLIC_API_URL=http://localhost:8000`.
3. **Handoff** — `:3000` (Next) and `:8080` (Flutter) are separate origins; custom token handoff is required.

## Production checklist

- [ ] Replace Turnstile test keys with production site key + `TURNSTILE_SECRET_KEY` (server-only, never `NEXT_PUBLIC_*`).
- [ ] Set `AUTH_ALLOW_TEST_HEADER=false` on Core.
- [ ] Tune `AUTH_CUSTOM_TOKEN_RATE_LIMIT` and edge/WAF limits (Cloudflare, Vercel).
- [ ] Enable **Firebase App Check** (web reCAPTCHA Enterprise / Play Integrity / DeviceCheck) — not wired in code yet; configure in Firebase Console then add client SDK.
- [ ] Monitor `429` on custom-token and Turnstile verify route.

## Related docs

- `concepts/core_platform_phase1.md` — auth handoff and Core API
- `web/.env.example`, `core/.env.example` — env vars
