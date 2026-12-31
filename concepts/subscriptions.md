# FBX Subscriptions & Businesses (Core / Postgres)

Living spec for platform tiers, owned businesses, business subscription products, and Stripe billing. Implementation lives in [`../../core/`](../../core/). Flutter integration: Phase 8 in [subscriptions phased plan](../.cursor/plans/subscriptions_postgres_phases_22f21f0f.plan.md).

Related: [core_platform_phase1.md](./core_platform_phase1.md), [migration_to_postgres.txt](../future/migration_to_postgres.txt), [fbx_concept.md § Discovery](./fbx_concept.md#discovery-and-matching) (universal recommendation feed for **all** tiers; v1 uses Firestore, not Core events API).

## FBX Payments (user-facing)

End users and Partners see **FBX Payments** / **Payout setup** in the app — not the underlying provider name. Checkout, billing hub, and Connect onboarding run **in-app** (embedded checkout + Financial Connections for bank linking).

**Operators / developers** still configure **Stripe** (Accounts v2, webhooks, env keys). Implementation is behind `fbx_platform.payments.facade` in Core and `lib/services/payments/*` adapters in Flutter. Outward API fields use neutral names (`payout_available_cents`, `payments_api_version`); DB columns remain `stripe_*` internally.

## Product model

| Concept | Rule | Stripe |
|---------|------|--------|
| **Common** | Default `users.role = common` | — |
| **Partner** | Upgrade from Common | **$39/mo** (`platform_subscriptions`, kind `partner`) |
| **Business entity** | Owned only by Partner; max **3** per owner | **$49/mo** per business (`business_subscriptions`) |
| **Business plans** | Owner sells up to **3** products to customers | Stripe Connect + Prices |
| **Memberships** | In-app buyers + external email customers | Connect subscriptions |

Legacy Flutter pricing ($20 Business / $100 Partner) and single `myBusinessId` are **deprecated**.

## fbx Plus

Plus shows which events have free food or drink. It is separate from Partner and Business ([issue 73](https://github.com/fbxjnotaro/fbx/issues/73)).

| | Rule |
|---|---|
| Switch | `PLUS_ENABLED`, off by default. Off: no sale, no links to Plus, and everyone sees the offers. The rules below apply when it is on |
| Price | CHF 4.90 per month or CHF 39 per year. Card only: TWINT sends the customer to a page hosted by TWINT |
| Screens | `/pricing`, `/plus/checkout`, `/plus`. No Stripe Checkout and no Customer Portal |
| Sale | Opens for everyone when all of fbx has 8 or more events with free food or drink in the next 90 days. The count for 50 km around the customer is shown but decides nothing |
| Plus only | Which events have the offer, what it is (`free_offer`), its map filter, its interests, and the new-event email |
| Cut | Made in Core. `free_food`, `free_drink` and `free_offer` are `null` for a viewer without Plus. The owner and the Admin see them |
| State | Only a signed webhook activates it. Cancelling and keeping the plan are also stored from Stripe's answer, so the page is right at once. A cancelled plan works until the paid period ends |
| Terms | `/terms`, in all five languages (`apps/web/src/content/terms/`). Sold only to people living in Switzerland: stated, not checked. Full refund on request within 14 days of the first payment or a yearly renewal, made by hand in Stripe |
| Emails | Payment received, payment failed, cancelled and new events, all through `mailer.py`. The Stripe customer has no email, so Stripe sends no receipt. No email shows the company's phone or address, so the payment email gives the invoice number and no link to the PDF at Stripe, which shows the address |

| Method | Path |
|--------|------|
| GET | `/v1/plus/offers?lat&lng`: prices and the totals on the whole map for everyone; `sale_open`, and `sale_count`, the events that decide it; the count around the point with a session |
| GET | `/v1/plus/me` |
| POST | `/v1/plus/checkout` `{ interval }` → `{ client_secret }` for the Payment Element |
| POST | `/v1/plus/cancel`, `/v1/plus/resume` |
| GET, POST, PUT | `/v1/plus/payment-method`: read the card, start a change, save the new card |

Tables: `plus_subscriptions` (one per Stripe subscription), `plus_notices` (emails already sent), `users.plus_customer_id`. Plus has its own Stripe customer because one customer cannot have active subscriptions in USD and CHF.

Stripe setup: `python -m fbx_platform.cli setup-plus-stripe` prints `STRIPE_PLUS_MONTH_PRICE_ID` and `STRIPE_PLUS_YEAR_PRICE_ID`. The webhook endpoint needs API version `2025-03-31` or later and these events: `customer.subscription.created`, `customer.subscription.updated`, `customer.subscription.deleted`, `invoice.paid`, `invoice.payment_failed`. Exact steps for the Stripe test and the launch, in Portuguese: [docs/plus-lancamento.md](../docs/plus-lancamento.md).

## Entity diagram

```mermaid
erDiagram
  users ||--o| user_profiles : has
  users ||--o{ platform_subscriptions : pays
  users ||--o{ businesses : owns
  businesses ||--o| business_subscriptions : pays
  businesses ||--o{ business_subscription_plans : offers
  businesses ||--o{ business_memberships : has
  businesses ||--o{ business_join_requests : receives
  business_subscription_plans ||--o{ business_memberships : enrolls
  users ||--o{ business_memberships : member
```

## Postgres tables

| Table | Purpose |
|-------|---------|
| `users` | + `stripe_customer_id`; `role` = common \| partner |
| `platform_subscriptions` | FBX Partner $39 sub per user |
| `businesses` | Owned business records + bank + Connect account |
| `business_subscriptions` | FBX $49/mo per business entity |
| `business_subscription_plans` | Up to 3 sellable plans per business |
| `business_memberships` | Customer enrollments |
| `business_join_requests` | In-app join requests |

## API (v1)

### Users

| Method | Path |
|--------|------|
| GET | `/v1/users/me` |
| PATCH | `/v1/users/me` |

`GET /v1/users/me` includes `platform_subscription` summary when present.

### Platform (FBX → user)

| Method | Path |
|--------|------|
| GET | `/v1/platform/subscription` |
| POST | `/v1/platform/checkout` `{ "kind": "partner" }` → `{ session_id, client_secret }` (embedded Checkout) |
| POST | `/v1/platform/checkout/confirm` `{ "session_id": "cs_..." }` — apply paid session after embedded complete (webhook fallback) |
| POST | `/v1/platform/checkout/sync` — recover latest paid Partner session from Stripe for current user |
| POST | `/v1/platform/portal` | **Deprecated (410)** — use in-app billing hub |

### Businesses

| Method | Path |
|--------|------|
| GET | `/v1/businesses?mine=true` |
| GET | `/v1/businesses/{id}` |
| POST | `/v1/businesses` |
| PATCH | `/v1/businesses/{id}` |
| DELETE | `/v1/businesses/{id}` |
| POST | `/v1/businesses/{id}/checkout` → `{ session_id, client_secret }` |
| POST | `/v1/businesses/{id}/checkout/confirm` `{ "session_id": "cs_..." }` |
| GET | `/v1/businesses/{id}/subscription` |

### Plans (nested)

| Method | Path |
|--------|------|
| GET | `/v1/businesses/{id}/plans` |
| POST | `/v1/businesses/{id}/plans` |
| PATCH | `/v1/businesses/{id}/plans/{plan_id}` |
| DELETE | `/v1/businesses/{id}/plans/{plan_id}` |
| POST | `/v1/businesses/{id}/plans/{plan_id}/checkout` → `{ session_id, client_secret }` |
| POST | `/v1/businesses/{id}/plans/{plan_id}/checkout/confirm` `{ "session_id": "cs_..." }` |

### Memberships & requests

| Method | Path |
|--------|------|
| GET/POST | `/v1/businesses/{id}/requests` |
| POST | `/v1/businesses/{id}/requests/{user_id}/accept` |
| POST | `/v1/businesses/{id}/requests/{user_id}/reject` |
| GET | `/v1/businesses/{id}/members` — enriched with `plan_name`, `plan_amount_cents`, `business_title`, `member_display_name`, `member_email` |
| POST | `/v1/businesses/{id}/members` `{ external_email, plan_id? }` — invite / pending row |
| DELETE | `/v1/businesses/{id}/members/{member_id}` — cancel membership |
| GET | `/v1/memberships/mine` — enriched consumer memberships |

### Billing (in-app hub — replaces Billing Portal)

| Method | Path |
|--------|------|
| GET | `/v1/billing/summary` — Partner + owned business subs |
| GET | `/v1/billing/invoices` |
| GET | `/v1/billing/payment-method` |
| POST | `/v1/billing/payment-method/setup` → `{ client_secret }` |
| POST | `/v1/billing/subscription/cancel` `{ subscription_id, kind, at_period_end }` |

**Flutter:** `FbxEmbeddedCheckoutSheet` (Stripe.js embedded on web; stub confirm on mobile). Profile → **Manage billing** opens `FbxBillingHubScreen` at `/profile/billing`. Customers ERP at `/business/customers`. Consumer subscribe at `/business/:id/plans/:planId/subscribe`.

### Connect (Accounts v2 — embedded in-app only)

| Method | Path |
|--------|------|
| GET | `/v1/businesses/{id}/connect/config` |
| POST | `/v1/businesses/{id}/connect/init` |
| GET | `/v1/businesses/{id}/connect/requirements` |
| PATCH | `/v1/businesses/{id}/connect/identity` |
| POST | `/v1/businesses/{id}/connect/person-token` |
| POST | `/v1/businesses/{id}/connect/person` |
| POST | `/v1/businesses/{id}/connect/files` |
| POST | `/v1/businesses/{id}/connect/documents` |
| POST | `/v1/businesses/{id}/connect/bank-session` |
| POST | `/v1/businesses/{id}/connect/bank-complete` |
| POST | `/v1/businesses/{id}/connect/accept-tos` |
| POST | `/v1/businesses/{id}/connect/submit` |
| GET | `/v1/businesses/{id}/connect/status` |

Deprecated (return 410): `POST /connect/hosted-fallback`, `GET /connect/dashboard-link`, `POST /connect/onboard`.

**Flow:** Partner pays $49 → `is_verified=true` → **in-app Flexboard wizard** at `/business/{id}/connect/onboard` (`/connect/init` … `/submit`). Requirements-driven steps: country → identity → representative → extra fields → documents → bank (Financial Connections) → terms → review. No Stripe-hosted Account Links or Express dashboard links in the UI.

**Role visibility (Flutter, `DATA_BACKEND=core`):**

| Role | Subscriptions UI | Business ERP |
|------|------------------|--------------|
| Common | Partner $39 upgrade only | Hidden |
| Partner (active $39) | Businesses, $49, Connect wizard, plans | After business picker |

Connected businesses use **Stripe Accounts v2** with `configuration.merchant`. Payout bank via in-app Financial Connections. **Accounts v2 must be enabled** on the platform Stripe account or `POST /connect/init` returns 503.

**Charge model:** Direct charges — business plan Checkout Sessions are created on the connected account with `subscription_data.application_fee_percent` (default 10%, env `STRIPE_CONNECT_APPLICATION_FEE_PERCENT`). Platform Partner ($39) and business entity ($49) checkouts remain on the platform account with v1 Customers.

### Fee summary for Partner settings

The Firestore ticket checkout (`/v1/payments/intent`, `/event-quote`, `/event-checkout`) is gone. `GET /v1/payments/fee-summary/{business_id}` still returns the Partner settings preview.

**Platform fee (tier-controlled, not self-service):** `STRIPE_PARTNER_EVENT_FEE_PERCENT` (default 8%) for Partner-owned tickets; `STRIPE_CONNECT_APPLICATION_FEE_PERCENT` (default 10%) for other roles.

**Display mode (per business, Partner-toggle):** `businesses.event_fee_display_mode` = `included` (fee deducted from list price) or `on_top` (fee added at checkout). Configured in Settings → Payments.

**Gating:** `POST /plans` and `POST /plans/{id}/checkout` require `connect_onboarding_complete` (merchant `card_payments` active).

### Selling tickets in CHF (sandbox only)

A signed-in person with a verified e-mail becomes a seller at `/sell` on the web. No Partner or Business subscription is needed. This is separate from the Connect flow above: it has its own table, `connect_sellers`, and does not use `businesses.stripe_connect_account_id`.

| API | Purpose |
|-----|---------|
| `GET /v1/sellers/me` | The caller's business and the state of its seller account |
| `POST /v1/sellers` | `{ title, entity_type }`: creates the business if needed and its Stripe account. Safe to repeat |
| `POST /v1/sellers/{business_id}/account-session` | Client secret for the embedded components. Only the business owner; everyone else gets 403, admins too |
| `PUT /v1/sellers/{business_id}/tax-details` | Optional legal name, address, UID and MWST rate for invoices. The owner only |

The organizer picks one way to sell per event (`tickets` in `POST`/`PATCH /v1/events`, stored as `events.ticket_mode`):

| `mode` | What happens | Who has the money |
|---|---|---|
| `fbx` | Card payment on fbx. `commission_bps` from `TICKET_COMMISSION_BPS` (default 1000) to 5000, and `fee_on_top`: added to the price or taken out of it | Stripe holds the seller's share until 3 days after the event |
| `twint` | Reservation, then the organizer's own TWINT payment link (`url`) with amount and code filled in | The organizer. fbx sees no payment, so the organizer confirms it |
| `on_site` | Reservation, paid at the door if it costs anything | The organizer |
| `external` | A link (`url`) to the organizer's ticket shop | The shop |

TWINT rules read on 30 December 2026: a private account may not receive money for commercial sales (terms for the app, 1.8), and the QR sticker of a merchant may not be used online. That is why fbx takes neither a mobile number nor a QR picture, only the payment link of a business (`https://go.twint.ch/1/e/tw?tw=acq.…`).

All four are closed unless Core has an `sk_test_` key, so nothing opens in production before the go-live decision. Card sales also need what the seller accounts need, `STRIPE_CONNECT_WEBHOOK_SECRET` included. Without it the other three still work, and the event form says that card payment is not set up.

As soon as an event has a price, the form asks how the organizer wants to get paid. Nothing is preselected on a new event or a draft, and the form does not publish without an answer. "Only show the price" is stored as no `ticket_mode`, which is also what older and imported events have.

An event sells by card when it is published, public, priced in CHF at 50 cents or more, not ended, and ending within 80 days, and the seller is active for card payments and transfers. One person holds one ticket per event. The visitor sees the full price everywhere, commission included. The buyer pays on `/tickets/{eventId}`. Core creates a destination-charge invoice with the seller as issuer and `on_behalf_of` the seller. `invoice.paid` on `/v1/webhooks/stripe` marks the order paid and sends the confirmation in the buyer's language (`de`, `en`, `es`, `fr` or `it`). A pending order holds the seat for 30 minutes.

**Payouts** (`ticket_payouts.py`, every `TICKET_PAYOUT_INTERVAL_SECONDS`): one payout per event, 3 days after its end. Core first asks Stripe about each payment. Refunded, partly refunded and disputed ones are left out, and so are events their owner took down. If the balance is not available yet, the payout waits. Stripe holds money 90 days at most, so a sold event cannot move beyond 80 days after its first sale.

**Not built:** a refund button (refund in the Stripe Dashboard with "reverse transfer"), and taking money back from the seller for a dispute after the payout. Stripe always debits fbx for a dispute. The seller bears a lost one, ticket amount and Stripe's CHF 20 fee (decided 2026-12-30, shown on the event form). Until this is built, fbx recovers it by hand. It must be in the seller terms before live sales. A payout the bank returns is logged as an error and needs a person.

| API | Purpose |
|-----|---------|
| `GET /v1/ticket-options` | `{ open, card }` for the event form. `card`: `unavailable`, `no_account`, `pending` or `ready` |
| `GET /v1/events/{event_id}/ticket` | Price, seller, and whether the ticket can be bought |
| `POST /v1/events/{event_id}/orders` | `{ amount_cents, locale }` → `{ order_id, client_secret }` |
| `POST /v1/events/{event_id}/reservations` | `{ amount_cents, locale }`: a place for `twint` and `on_site` |
| `POST /v1/reservations/{id}/paid` | The organizer confirms the payment |
| `POST /v1/reservations/{id}/cancel` | The visitor while unpaid, or the organizer |
| `GET /v1/events/{event_id}/sales` | For the organizer: names, codes, amounts, commission and payout |
| `GET /v1/orders/{id}` | The buyer's order |
| `GET /v1/orders/{id}/invoice.pdf` | The invoice PDF, after payment |

- Onboarding, status, payments and payouts are embedded Stripe components on the fbx site. There is no hosted Stripe page and no Express dashboard.
- Payouts are manual. The seller cannot withdraw, use instant payouts or change the schedule.
- Every route answers 503 `sellers_unavailable` unless Core has an `sk_test_` key, a `pk_test_` key and `STRIPE_CONNECT_WEBHOOK_SECRET`.
- fbx shows the state stored from webhooks. An event is only a signal: Core reads the account again from Stripe.

#### Second factor

Stripe's own user authentication is disabled in the embedded components (`disable_stripe_user_authentication`), so fbx asks for a second factor itself. Signing in does not change, with a password or with Google. `POST /v1/sellers`, `POST /v1/sellers/{business_id}/account-session` and `PUT /v1/sellers/{business_id}/tax-details` answer 403 `second_factor_required` unless the session gave a code in the last 30 minutes (`SECOND_FACTOR_VALID_MINUTES`). `GET /v1/sellers/me` shows the state of the account and the tax details, which are printed on every invoice, and does not need it.

| API | Purpose |
|-----|---------|
| `GET /v1/auth/second-factor` | Set up or not, given in this session or not, recovery codes left |
| `POST /v1/auth/second-factor/setup` | E-mails a 6-digit code. Also starts the change to another phone |
| `POST /v1/auth/second-factor/setup/email` | `{ code }` from the e-mail → secret and QR code for the authenticator app |
| `POST /v1/auth/second-factor/setup/app` | `{ code }` from the app → turned on, 10 recovery codes shown once |
| `POST /v1/auth/second-factor/verify` | `{ code }` from the app, or a recovery code |
| `POST /v1/auth/second-factor/recovery-codes` | 10 new recovery codes, the old ones stop working |

- Once it is set up, changing the phone or the recovery codes needs a fresh second factor.
- Each code works once. After 5 wrong codes nothing is accepted for 15 minutes, and then each further wrong code locks again until a right one is given.
- A password reset does not remove the second factor.
- Secrets are encrypted with `SECOND_FACTOR_KEY`. Without that key nobody can set up or open a seller account.
- **Lost phone and lost recovery codes:** check who is asking, then run `docker compose exec core python -m fbx_platform.cli reset-second-factor <e-mail>`. It removes the second factor, signs the user out everywhere and tells them by e-mail.
- A Stripe session that is already open in the browser lives until Stripe ends it, also when the 30 minutes run out first.

**Not covered:** the older Connect flow above (`/v1/businesses/{id}/connect/...`) still needs only a login, and it is not limited to test keys.

### Webhooks

| Method | Path | Secret |
|--------|------|--------|
| POST | `/v1/webhooks/stripe` | `STRIPE_WEBHOOK_SECRET` |
| POST | `/v1/webhooks/stripe/connect` | `STRIPE_CONNECT_WEBHOOK_SECRET` |

Both refuse an event without a valid signature, also when the secret is not set. A processed event id is kept in `stripe_events`, so a repeat does nothing. A failed event is not kept, so Stripe's retry runs it again.

`/v1/webhooks/stripe` also receives `invoice.paid` for ticket orders. `/v1/webhooks/stripe/connect` needs the v2 (thin) events of `v2.core.account`: `v2.core.account[configuration.merchant].capability_status_updated`, `v2.core.account[configuration.recipient].capability_status_updated` and `v2.core.account[requirements].updated`. The v1 `account.updated` is ignored: in the sandbox it arrived about 14 seconds before the v2 account changed.

## Stripe setup (test mode)

1. **Enable Accounts v2** in Stripe Dashboard → Connect settings ([docs](https://docs.stripe.com/connect/accounts-v2)).
2. Create Products/Prices in Stripe Dashboard (or use env price IDs):
   - Partner platform: $39/mo → `STRIPE_PARTNER_PRICE_ID`
   - Per business: $49/mo → `STRIPE_BUSINESS_PRICE_ID`
3. Core `.env`: `STRIPE_SECRET_KEY`, `STRIPE_PUBLISHABLE_KEY`, `STRIPE_WEBHOOK_SECRET`, `STRIPE_CONNECT_APPLICATION_FEE_PERCENT`, price IDs, redirect URLs. **Do not** put the secret in `front/`.
4. Web `.env.local`: `NEXT_PUBLIC_STRIPE_PUBLISHABLE_KEY` (optional, for future Stripe.js on marketing).
5. Flutter (all platforms): `--dart-define=STRIPE_PUBLISHABLE_KEY=pk_test_...` for PaymentSheet and embedded Connect (Financial Connections, live-mode person tokens).
6. Webhook endpoint: `https://api.functionalbox.com/v1/webhooks/stripe`
7. Events:
   - `checkout.session.completed`
   - `customer.subscription.updated`, `customer.subscription.deleted`
   - for [fbx Plus](#fbx-plus): `customer.subscription.created`, `invoice.paid`, `invoice.payment_failed`
   - `v2.core.account.created`, `v2.core.account.updated`
   - (optional during v1→v2 transition) `account.updated`

**Local Stripe CLI:**

```bash
stripe listen --forward-to localhost:8000/v1/webhooks/stripe \
  --events checkout.session.completed,customer.subscription.created,customer.subscription.updated,customer.subscription.deleted,invoice.paid,invoice.payment_failed,v2.core.account.updated,v2.core.account.created
```

When `STRIPE_SECRET_KEY` is unset, Core returns stub checkout URLs (local dev / pytest).

## Firestore → Postgres mapping

| Firestore | Postgres |
|-----------|----------|
| `users.status` = Partner | `users.role` = partner + `platform_subscriptions` |
| `users.myBusinessId` | `businesses` row(s) by `owner_id` |
| `businesses` collection | `businesses` + `business_subscriptions` |
| `businesses.isVerifed` | `businesses.is_verified` |
| `customerList` | `business_memberships` |
| `receivedRequests` | `business_join_requests` |
| `deviceNotificationList` | separate wave (`user_push_devices`) |

## Limits (enforced in API)

- Partner businesses: max 3 per `owner_id`
- Active plans per business: max 3
- Create business: requires `role = partner` and active platform subscription

## Manual test checklist

- [ ] Common user cannot POST `/v1/businesses`
- [ ] Partner checkout → webhook → `role=partner`
- [ ] Create 3 businesses; 4th returns 422
- [ ] Business checkout $49 → `is_verified=true`
- [ ] Embedded Connect init after $49 verified
- [ ] Connect submit / webhook sets `connect_onboarding_complete`
- [ ] Hosted fallback returns Account Link URL when needed
- [ ] After Connect onboarding webhook, `connect_onboarding_complete=true`
- [ ] Plan create blocked until Connect ready (402)
- [ ] Create 3 plans; 4th returns 422
- [ ] Plan checkout opens Stripe (direct charge on connected account)
- [ ] Join request accept creates membership
- [ ] Flutter: verified business shows Connect status + plans UI
- [ ] `uv run pytest` green
