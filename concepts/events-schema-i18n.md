# fbx - Event schema, i18n, and insert paths

Living product rules for the events table and the same structure used by import, scraper-normalize, and signed-in CRUD/bulk.

Locales we support today: **`en`, `de`, `fr`, `it`, `es`** (see [i18n.md](./i18n.md)). Fallback: **`en`**.

Related: [fbx_eventos-import.md](./fbx_eventos-import.md), [calendar_feature.md](./calendar_feature.md), [subscriptions.md](./subscriptions.md), [events-monetization-competitors.md](./events-monetization-competitors.md).

## One structure, three writers

| Writer | Auth | Path |
|--------|------|------|
| Signed-in user (single) | Session | `POST /v1/events` |
| Signed-in user (bulk) | Session | `POST /v1/events/bulk` (same row shape as CSV/JSON) |
| Importer / normalizer | Service role | Same row shape → `source=imported` |

Do not invent a second event model for scrape vs UI.

## Canonical fields (collect → DB)

Core row (non-localized):

| Field | Type | Notes |
|-------|------|--------|
| `id` | uuid | Server |
| `owner_id` | string | User or system importer account |
| `business_id` | uuid? | Required for paid checkout when owner has businesses |
| `slug` / external keys | string? | `external_id` for bulk dedupe |
| `location` | text | Venue label |
| `latitude`, `longitude` | numeric? | Required for map pin |
| `starts_at`, `ends_at` | timestamptz | |
| `timezone` | IANA string | Source timezone |
| `is_all_day` | bool | |
| `is_public` | bool | |
| `price_cents` | int? | `0` = free entry. Null = price unknown, never shown as free |
| `currency` | char(3) | Default from market |
| `member_limit` | int | `0` = unlimited |
| `recurrence_rule` | text | Empty = none |
| `tags` | text[] | sport/wellness/skills |
| `free_entry`, `free_food`, `free_drink` | bool | Map filters. Food and drink are shown only to [fbx Plus](./subscriptions.md#fbx-plus) |
| `free_offer` | text | What is free and on which conditions. Required for an imported row with `free_food` or `free_drink` |
| `kind` | enum | `sport` \| `wellness` \| `community` \| … |
| `source` | enum | `user` \| `imported` \| `partner_feed` |
| `source_name`, `source_url` | text? | Attribution |
| `organizer_email` | text? | Outreach / contact |
| `status` | enum | `draft` \| `published` \| `archived` \| `pending_outreach` |
| `source_locale` | locale code | Detected or declared |
| `listing_credits_spent` | int | Monetization |
| `commission_bps` | int | Basis points; see monetization doc |
| `created_at`, `updated_at` | timestamptz | |

### Multilingual table

Do not store only one `name`/`description` if we translate.

Option A (preferred): `event_translations`

| Column | Notes |
|--------|--------|
| `event_id` | FK |
| `locale` | `en`\|`de`\|`fr`\|`it`\|`es` |
| `title` | |
| `description` | |
| `translation_status` | `source` \| `machine` \| `human` |

Every event has exactly one `source` locale row. Missing locales get machine fill on ingest or on first request. UI shows request locale with fallback chain → `en` → source.

Keep legacy columns `events.name` / `events.description` as denormalized copy of source locale until callers migrate (one wave, then drop).

## Language detect + translate

1. If writer sends `source_locale`, trust it.
2. Else detect from title+description (library or API).
3. Translate into each missing supported locale.
4. Store machine rows with `translation_status=machine`. Organizer can edit later → `human`.

Cost control: translate on publish, not on every draft keystroke. Bulk import: batch jobs.

## JSON / CSV exchange shape

Align with [calendar_feature.md](./calendar_feature.md) headers; extend:

```text
external_id,source_locale,title,description,location,latitude,longitude,
from_datetime,to_datetime,timezone,is_all_day,price_cents,currency,
member_limit,is_public,kind,tags,free_entry,free_food,free_drink,free_offer,
source_name,source_url,organizer_email,commission_bps,recurrence_rule
```

JSON array uses the same keys (snake_case). Bulk endpoint accepts `{ "events": [ … ] }` with per-row errors.

## Monetization hooks (product rules)

Full analysis and competitor tables: [events-monetization-competitors.md](./events-monetization-competitors.md).

**Recommended (adjusted after competitor pass).** Jefferson baseline kept as options until he confirms.

| Rule | Recommended behavior |
|------|----------------------|
| Listing | Always free (free and paid events) |
| Credits | Spend on **reach** (`boost_until` window), not on the right to list. Track spend in `listing_credits_spent` or rename to `boost_credits_spent` when implementing |
| fbx checkout + abo | Floor `commission_bps` ≥ 300. Prefer lower floor for own CRM / invited buyers if attribution exists |
| External / door pay | 0% platform commission (fbx not in money flow) |
| Booster | Organizer may raise `commission_bps` above floor (cap TBD). Rank uses capped boost weight. UI shows **Sponsored** |
| Buyer price | All-in. Boost never via `on_top` |
| Stripe | Prefer organizer pays processing (`fees_collector: stripe`). CHF/EUR + TWINT for CH |

Legacy Core 8%/10% role fees stay until **PR-E2**.

## Out of scope here

- Running HTML scrape on Contabo prod IP ([fbx_eventos-import.md](./fbx_eventos-import.md)).
- Flutter UI.
