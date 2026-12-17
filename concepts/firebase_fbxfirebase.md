# Firebase project: fbxfirebase

All clients use project **`fbxfirebase`** (sender ID `124103569649`). Config source of truth: `lib/firebase_options.dart` (FlutterFire).

## Local env files

| File | Purpose |
|------|---------|
| `web/.env.local` | Next.js Firebase Web SDK + `NEXT_PUBLIC_API_URL` |
| `core/.env` | `FIREBASE_PROJECT_ID=fbxfirebase` |
| `core/firebase-service-account.json` | Admin SDK key from **fbxfirebase** (gitignored) |

**Important:** `firebase-service-account.json` must have `"project_id": "fbxfirebase"`. A key from `jntest` or `fbxbase` will break custom-token handoff.

## Console checklist

1. **Authentication** → Email/Password + Google enabled.
2. **Authorized domains** → `localhost`, production hosts.
3. **Firestore** → enable if using Flutter user profiles.
4. **Service account** → download Admin JSON for Core.

## Google Sign-In (native mobile)

`android/app/google-services.json` may list empty `oauth_client` until Google is enabled in Console. Then:

1. Re-run `flutterfire configure --project=fbxfirebase`, or re-download `google-services.json`.
2. Copy **Web client ID** to `lib/utils/authUtils/google_sign_in_config.dart` (`webClientId`).

Next.js Google login uses Firebase Auth + `web/.env.local` (no `google_sign_in_config.dart`).

## Verify migration

```bash
rg 'fbxbase' front web core --glob '!**/.venv/**' --glob '!**/Pods/**'
```

Should only hit historical docs or comments, not active config.

## Run stack

```bash
# Core
cd core && uv run uvicorn apps.fbx_api.main:app --reload --port 8000

# Marketing
cd web && npm run dev

# Flutter web
cd front && flutter run -d chrome --web-port=8080
```

Login on `:3000` → handoff to `:8080` with `?fbx_token=...`.
