# FBX Product Concept

Living document for the Functional Box (FBX) product vision, user tiers, and phased roadmap. Use this when prioritizing features; implementation details for bulk calendar import are in [calendar_feature.md](./calendar_feature.md).

---

## Vision and positioning

FBX is a **recommendation service** for local **events and services**: users complete profile (interests, skills, location), get **matched recommendations**, and book (free or paid). **Partners** are content creators who publish events (single create today; bulk CSV later). Infrastructure: **Core API** (FastAPI + Postgres), **Firebase Auth**, **OneSignal** push; marketing on **Next.js** (`web/`). See [core_platform_phase1.md](./core_platform_phase1.md). Locales: [i18n.md](./i18n.md).

FBX also serves a **fitness / functional network** heritage: home box, professionals, gyms—copy may still mention this on older screens until refreshed.

Landing copy today ([`lib/views/external/lading_screen.dart`](../lib/views/external/lading_screen.dart)):

> We are a fitness network. We help you build your home gym (your home box), to find professionals and gyms, buy and sell your gym stuff. Run your business with our subscription system.

**Core consumer loop**

1. Sign up (freemium).
2. Complete profile: interests, competencies/skills, location, optional social links.
3. Receive a list of **nearby events** matched by simple rules (geo + interests/tags)—ML later.
4. Reserve or request a place; pay via Stripe when the event is paid.

**Core business loop**

1. Upgrade to Business (or Partner).
2. Manage customers, requests, bank/payout details.
3. Publish events (single UI or bulk CSV—see calendar doc).
4. Common users discover and book those events.

---

## User tiers

Defined in code as `UserStatus` in [`lib/modals/user_model.dart`](../lib/modals/user_model.dart): `Common`, `Business`, `Partner`.

Subscription facilities are listed in [`lib/views/internal/editProfile/subscription_profile_screen.dart`](../lib/views/internal/editProfile/subscription_profile_screen.dart). Charges in [`lib/utils/business_utils.dart`](../lib/utils/business_utils.dart): **Business $20**, **Partner $100** (amounts may change in product).

### Common (freemium)

| Capability | Notes |
|------------|--------|
| Make posts, join events, add friends | Social layer |
| Add free events | Limited creator ability |
| Manage calendar | Personal calendar |
| Profile | Interests, competencies, location, bio |
| Discovery | Nearby events via queries (v1), not ML |
| Booking | Free RSVP; paid events via Stripe when enabled |

**Monetization ideas:** caps on recommendations/day, premium discovery, ads—TBD.

### Business

| Capability | Notes |
|------------|--------|
| Everything in Common | Same account type, higher `status` |
| Add paid events | Stripe checkout |
| Pay commission per event | Platform take rate |
| Customers & requests | [`BusinessTemplate`](../lib/widgets/templates/business_template.dart): Home, Customers, Requests, Bank, Details |
| Verification | Business record + `isVerifed` after payment flow |

**Product direction (not fully built):** **Windows / macOS + iPad / Android tablet** as a **light ERP** for a solo or small gym/studio:

- Customers and leads (requests → accept).
- Event/class creation and calendar (including bulk import).
- Bookings / capacity.
- Paid events and payouts (Stripe Connect—see gaps below).
- Simple reporting (revenue, fill rate)—later.

**Explicitly out of scope for “micro-ERP” v1:** full accounting, payroll, multi-warehouse inventory.

### Partner

| Capability | Notes |
|------------|--------|
| Download desktop version | In subscription copy today |
| Add private customer | Higher-touch CRM |
| Annual subscription charges | Higher tier ($100 in code) |

**Open product decision:** Clarify Partner vs Business so Partner is not “Business but 5× price” only. Suggested split:

- **Business** — day-to-day ERP on web + desktop + tablet (calendar, clients, paid events).
- **Partner** — networks, franchises, affiliates: private client lists, lower commission, API/white-label, or multi-location tools.

*Today’s code assigns “Download Desktop Version” to Partner; Business desktop ERP is the stated goal—reconcile when implementing subscriptions.*

---

## Discovery and matching

**Universal feed (v1):** After login, **every tier** (Common, Partner, Business) sees the same **“For you near [place]”** recommendation grid at the top of the dashboard. Monetization tiers only change **what users can publish**; consumption is tier-agnostic. Partner/Business creator sections (calendar, ERP stats) sit **below** the feed.

**Data (v1):** Firebase Auth + **Firestore** for users, events, discovery prefs, and push — no Core `/events/recommendations` API in v1.

### Version 1 (rules, no ML)

- **User location:** profile city (`location` string) **and** optional browser/device GPS when `useDeviceLocation` is on. Effective coords prefer fresh device (&lt; 24h), else profile-geocoded lat/lng.
- **User prefs (Settings → Discovery):** `recommendationRadiusKm` (default **25**, options 5–100), `showOwnEventsInFeed` (default off), `useDeviceLocation` (default on).
- **Event location:** `location` text geocoded to `latitude` / `longitude` on create, update, and CSV import (Nominatim). Events without coords still appear with tag-only ranking.
- **Feed:** Firestore `events` where `isPublic == true`, paginated by `from`; client-side filter by radius, exclude past events, optional exclude own events; score = tag overlap + audience level + distance proximity + text fallback.
- **Firestore index (required once):** composite on `events`: `isPublic` (Asc) + `from` (Asc). Defined in [`firestore.indexes.json`](../firestore.indexes.json); deploy with `./scripts/deploy_firestore_indexes.sh` or create in Firebase Console.
- **UX:** Hover cards + in-feed detail overlay (join/book without leaving scroll position); infinite scroll load-more.

#### Firestore user fields (discovery)

| Field | Type | Default | Purpose |
|-------|------|---------|---------|
| `recommendationRadiusKm` | number | `25` | Max distance for feed |
| `useDeviceLocation` | bool | `true` | Allow browser/GPS coords |
| `showOwnEventsInFeed` | bool | `false` | Include events where `ownerId == uid` |
| `latitude` | number? | null | Resolved user lat |
| `longitude` | number? | null | Resolved user lng |
| `locationUpdatedAt` | timestamp? | null | Freshness for device coords |

#### Firestore event fields (geo)

| Field | Type | Purpose |
|-------|------|---------|
| `latitude` | number? | Geocoded from `location` on save |
| `longitude` | number? | Geocoded from `location` on save |

#### Manual test matrix (v1)

- [ ] Common / Partner / Business each see discovery grid first after login
- [ ] Settings radius change refreshes feed
- [ ] Device location on web (Chrome) + fallback to profile city
- [ ] Create event with address → appears when inside radius
- [ ] Card hover on web; tap opens overlay; X closes without losing scroll
- [ ] Scroll to bottom loads next page; paid event Book works from overlay

### Version 2 (ML)

- Use RSVP, views, and attendance history for “people like you also booked…”
- Requires enough data per city/cohort.

### Dependencies

| Requirement | Why |
|-------------|-----|
| Reliable geolocation | Bad location → bad recommendations |
| Event supply | Empty city kills retention |
| Trust & safety | Host verification, refunds policy |
| Consistent event schema | Same fields for manual and bulk create |

---

## Payments

- **Paid events (one-time):** Connect embedded Checkout via Core [`/v1/payments/event-checkout`](../core/apps/fbx_api/routers/payments.py) — web + mobile ([`FbxEmbeddedCheckoutSheet`](../lib/widgets/billing/fbx_embedded_checkout_sheet.dart), [`joinEvent`](../lib/utils/event_utils.dart)). Platform fee by tier; included/on-top display per business in Settings → Payments.
- **Business subscription:** payment upgrades `UserStatus` via [`businessPaymentAndVerification`](../lib/utils/business_utils.dart).
- **Transactions:** legacy Firestore ledger in [`transaction_utils.dart`](../lib/utils/transaction_utils.dart) — deprecated for new paid events; use `event_payments` in Postgres.

### Known gaps (document before production)

| Gap | Risk |
|-----|------|
| Legacy PaymentIntent path | Deprecated — do not use for new paid events |
| Firestore events not in Postgres | Quote/checkout reads Firestore event docs |
| Withdrawal / payout UI | Connect balance API exists; full cash-out UX TBD |

---

## Competitive landscape (summary)

No single app owns the full FBX stack globally; competitors cover **slices**:

| Slice | Examples | FBX angle |
|-------|----------|-----------|
| Interest + local events | Meetup, Let's, Sociable, Thirdly | Profile + nearby + RSVP |
| Ticketing / paid | Eventbrite, Luma, DICE | Paid workshops/classes in fitness niche |
| Fitness ops | Mindbody, Gymdesk, Wodify | Lighter ERP + consumer discovery in one brand |
| Social calendars | Facebook Events | Weak personalization and skills |

**Wedge:** fitness / functional wellness + **skills/level in profile** + **host tools + discovery** in one product, city by city.

---

## Platform strategy

| Surface | Audience | Notes |
|---------|----------|--------|
| Web | Common + Business | Dashboard, calendar; responsive layout |
| Mobile | Common + light Business | Discovery, RSVP, notifications |
| Desktop (Win/macOS) | Business / Partner | Dense ERP UI, keyboard, bulk CSV import |
| Tablet (iPad, Android pad) | Business | Same layout family as desktop |

**Recommendation:** Shared Flutter codebase; **separate entry routes or shells** for consumer home vs business back-office to avoid one navigation tree doing everything.

Relevant paths today:

- Consumer dashboard: [`lib/views/internal/dashboard_screen.dart`](../lib/views/internal/dashboard_screen.dart)
- Business shell: [`lib/widgets/templates/business_template.dart`](../lib/widgets/templates/business_template.dart)
- Calendar: [`lib/views/internal/calendar_event_screen.dart`](../lib/views/internal/calendar_event_screen.dart)
- Flexboard migration: [flexboard_migration.md](./flexboard_migration.md)

---

## Codebase snapshot (concept vs built)

| Area | Status |
|------|--------|
| `UserStatus` + subscription UI | Exists |
| `BusinessModel` (customers, requests, bank) | Exists |
| Business Home screen | Stub (`Text('Home')`) |
| Event CRUD | [`AddEventScreen`](../lib/views/internal/add_event_screen.dart), [`addEvent()`](../lib/utils/event_utils.dart) |
| Bulk event import | **Not built** — spec in [calendar_feature.md](./calendar_feature.md) |
| Stripe web + backend | Incomplete |
| Universal discovery feed (all tiers) | **Built (v1)** — [`DashboardDiscoveryController`](../lib/controllers/dashboard_discovery_controller.dart), Settings prefs, geocoding on save |

---

## Architecture (high level)

```mermaid
flowchart TB
  subgraph common [CommonUser]
    Profile[Profile interests skills location]
    Discover[Discover nearby events]
    Book[Reserve free or paid]
  end
  subgraph business [BusinessUser]
    ERP[Desktop tablet ERP]
    Events[Create manage events]
    CRM[Customers requests]
  end
  subgraph data [Backend]
    CoreAPI[(Core API Postgres)]
    Firestore[(Firestore legacy social events)]
    Stripe[Stripe payments]
  end
  Profile --> Discover --> Book
  Events --> Discover
  ERP --> Events
  CRM --> Events
  Book --> CoreAPI
  Events --> CoreAPI
  Profile --> CoreAPI
  Book --> Stripe
  Events --> Stripe
```

---

## Phased roadmap

### Phase A — Consumer foundation

- Profile completion (interests, location).
- Event list by geo + tags (simple queries).
- RSVP and calendar for Common users.
- Fix Stripe architecture (backend intents; web if required).

### Phase B — Calendar and bulk import

- Calendar as primary Business feature.
- CSV import: validate → preview → confirm → batch create ([calendar_feature.md](./calendar_feature.md)).
- Template download and parser tests.

### Phase C — Business ERP depth

- Real Business Home (metrics, today’s classes).
- Attendance, packages/memberships (optional).
- Stripe Connect for hosts.
- Desktop/tablet layouts for Business tier.

### Phase D — Growth

- ML recommendations.
- Geocoding pipeline for `location` → lat/lng.
- Partner tier differentiation (private clients, desktop, API).
- City-by-city launch with host onboarding.

---

## Open decisions

1. **Partner vs Business desktop** — Which tier gets native desktop first; update subscription copy accordingly.
2. **Common user bulk import** — Allow with low row cap (e.g. 5) or Business-only in v1.
3. **Freemium limits** — What is gated (discovery count, paid host tools, CSV rows).
4. **Niche** — Stay fitness-first vs general local events.
5. **Backend** — Subscriptions/businesses on Core Postgres ([subscriptions.md](./subscriptions.md)); events/profile migration in progress; social/chat may stay on Firestore temporarily.

---

## Related documents

- [calendar_feature.md](./calendar_feature.md) — Bulk event CSV format, validation, preview flow, implementation checklist.
