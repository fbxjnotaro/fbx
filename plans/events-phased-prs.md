# Events schema, i18n, monetization, CRUD. Multi-phase plan

**Goal:** ship a single event shape for map + organizer CRUD + bulk, with locales and the credit/commission rules, without Contabo-prod scraping.

**Plan is the deliverable.** No full implementation in this pass.

## What changes

Postgres/API event model gains translations, discovery flags, monetization fields, and bulk insert. Web gets organizer CRUD/import on top of Map Home. Fee quote moves to per-event `commission_bps` with abo floors.

## PR landing order and dependency graph

```text
trunk = dev

PR-E0  search bbox + date filter + owner join  [from dev]  ──┐  before volume import
PR-E1  schema + translations + flags          [from dev]  ──┤
PR-E2  fee model + credits ledger               [from dev]  ──┼── prefer after E1
PR-E3  CRUD/bulk API parity                     [needs E1] ──┤
PR-E4  web organizer UI (single + list)         [needs E3] ──┤
PR-E5  web bulk import UI                       [needs E3, E4]
PR-E6  map filters + ranking boost hooks        [needs E1, E2]
PR-E7  translate job                            [needs E1]
PR-E8  importer worker (non-prod IP) optional   [needs E0, E1, E3; gated by legal]
```

Independent from `dev`: **E0**, **E1**, and **E2** if it only touches payments/credits tables.  
Review-gated (operator UI review before merge): **E4**, **E5**, **E6**.

## PR-E0. Search scale before volume

- [ ] Depends on: nothing (branch from `dev`)
- [ ] Files: `apps/core/.../events.py` search path; index on lat/lng if missing
- [ ] One change: SQL bounding-box prefilter, `starts_at >= now()`, batch-load owners. Stop loading every public event into Python per request.
- [ ] Result: search stays usable as the table grows
- [ ] Verify:
  - [ ] Unit: bbox + date filter fixtures
  - [ ] Live: same Lisbon 10 km query against seeded DB
  - [ ] Perf: at 50k public events, median search **under 200 ms** local (today’s SQLite bench was ~750 ms with full table scan; measured in crawler analysis). Fail if ≥ trunk median at same seed without the prefilter win documented.

## PR-E1. Event schema + multilingual

- [ ] Depends on: nothing (branch from `dev`)
- [ ] Files: `apps/core` models/migrations, schemas, events router read paths; `concepts/events-schema-i18n.md` already describes target
- [ ] One change: `event_translations` + flags (`free_*`, `kind`, `source*`, `status`, `source_locale`); denormalized source title kept
- [ ] Result: migrate up; `GET` event returns translations map; old clients still see `name`/`description`
- [ ] Verify:
  - [ ] Unit: migration + model round-trip
  - [ ] Live: create row with `en` source + `de` machine stub; `GET` with `Accept-Language: de` returns German title
  - [ ] Perf: `GET /v1/events/search` p95 vs trunk baseline on same seed; fail if p95 > trunk + 20% at 1k public events

## PR-E2. Credits + commission floor

- [ ] Depends on: E1 preferred (event id for credit spend / `commission_bps`); Jefferson decisions on credits-for-reach and `fees_collector`
- [ ] Files: `fee_service.py`, payments quote/checkout, Connect account defaults, credits tables, `subscriptions.md` note
- [ ] One change: replace hard-coded 8-10% with floor/cap + per-event `commission_bps`; listing free; credits debit **boost windows** not publish; set `fees_collector` intentionally
- [ ] Result: quote shows all-in buyer price; boost never `on_top`; free publish never requires credits
- [ ] Verify:
  - [ ] Unit: quote matrix (free, paid external 0%, paid 3%, boost 10%, Swiss card break-even with application collector)
  - [ ] Live: Partner checkout; Connect application fee matches `commission_bps`
  - [ ] Perf: quote endpoint p95 ≤ 100ms local excluding Stripe network

## PR-E3. CRUD + bulk API

- [ ] Depends on: E1
- [ ] Files: `apps/core/.../events.py`, schemas, tests
- [ ] One change: `POST/PATCH` accept full field set; `POST /v1/events/bulk` same validators; idempotent `external_id` per owner
- [ ] Result: signed-in user inserts many events with one structure
- [ ] Verify:
  - [ ] Unit: validator + bulk partial failure
  - [ ] Live: auth user posts 3-event JSON; all appear on `GET /v1/events/search`
  - [ ] Perf: bulk 100 rows completes < 5s local excluding geocode

## PR-E4. Web organizer single CRUD

- [ ] Depends on: E3
- [ ] Files: `apps/web` routes/components per [events-crud-ux.md](../concepts/events-crud-ux.md)
- [ ] One change: create/edit/list wired to Core
- [ ] Result: organizer publishes free event end-to-end on staging
- [ ] Verify:
  - [ ] Unit/component: form validation
  - [ ] Live: desktop+mobile publish free + paid-draft; map pin appears when public+coords
  - [ ] Perf: edit form TTI acceptable on staging; no extra full map remount on save
  - [ ] **Operator review** before merge

## PR-E5. Web bulk import

- [ ] Depends on: E3, E4
- [ ] Files: `apps/web` import UI; template download
- [ ] One change: CSV/JSON preview → bulk API
- [ ] Result: 10-row template import on staging
- [ ] Verify: live preview errors; confirm credits summary; **operator review**

## PR-E6. Map filters + boost ranking

- [ ] Depends on: E1, E2
- [ ] Files: Core search + web Map Home filters/sort; i18n “Sponsored” strings
- [ ] One change: honor `free_*` / `kind` / tags; capped boost weight; **Sponsored** on card/sheet/pin chrome (not floating sticker spam)
- [ ] Result: filters match UX; paid ranking disclosed
- [ ] Verify: live filter scenarios; ranking fixture with label; **operator review**; perf search p95 gate as E0/E1

## PR-E7. Detect + translate job

- [ ] Depends on: E1
- [ ] Files: worker/job in Core or sidecars; provider client
- [ ] One change: on publish, fill missing locales
- [ ] Result: `es` event gains `en`/`de`/`fr`/`it` machine rows
- [ ] Verify: live one-event pipeline; cost log per event; idempotent re-run

## PR-E8. Importer acquisition (optional)

- [ ] Depends on: E0, E1, E3; **legal source list approved** (no Eventbrite/Meetup/Facebook scrape)
- [ ] Files: separate worker deploy; **not** Contabo prod API egress
- [ ] One change: feed/API → normalize → free publish / paid outreach queue
- [ ] Result: documented source produces N free events/day
- [ ] Verify: no scrape from API IP (egress check); attribution present; outreach dry-run
- [ ] Blocked until Jefferson approves sources + host

## Unproven until execution

- Final credit price points and CHF/EUR packs.
- Translation provider choice and per-event cost.
- Exact Contabo inventory size for a dedicated scraper VPS.
- Whether Partner and Business both get zero listing credits or only one tier.

## Hand-off

Concepts: `concepts/fbx_eventos-import.md`, `concepts/events-schema-i18n.md`, `concepts/events-monetization-competitors.md`, `concepts/events-crud-ux.md`. 
Execution starts only on explicit go.
