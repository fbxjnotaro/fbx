# Firestore → Core cutover (subscriptions & businesses)

After Core migration `003` and Flutter `DATA_BACKEND=core`:

## 1. Backfill Postgres

```bash
cd core
uv sync --group auth
export DATABASE_URL=postgresql+psycopg://fbx:fbx@localhost:5432/fbx
export GOOGLE_APPLICATION_CREDENTIALS=./firebase-service-account.json
uv run python scripts/firestore_subscriptions_backfill.py --dry-run
uv run python scripts/firestore_subscriptions_backfill.py
```

Users must exist in Postgres first (`GET /v1/users/me` after login).

## 2. Enable Flutter Core backend

```bash
flutter run -d chrome --web-port=8080 \
  --dart-define=DATA_BACKEND=core \
  --dart-define=CORE_API_URL=http://localhost:8000
```

## 3. Stop Firestore writes (subscriptions)

When `DATA_BACKEND=core`, these paths are unused by `/profile/subscriptions`:

- `lib/utils/business_utils.dart` — `addUserBusinessRecordToFirestore`, `businessPaymentAndVerification`
- `users.myBusinessId`, `users.status` in Firestore

Do not delete Firestore data until all clients use Core.

## 4. Stripe production

- Set Core `.env` Stripe keys and webhook URL
- Partner Price $39, Business entity Price $49 in Stripe Dashboard

See [subscriptions.md](./subscriptions.md).
