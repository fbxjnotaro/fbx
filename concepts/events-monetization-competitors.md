# fbx - Event monetization vs competitors

Explanation doc. Product rules for engineers live in [events-schema-i18n.md](./events-schema-i18n.md). Subscriptions context: [subscriptions.md](./subscriptions.md).

## Proposed fbx model

| Surface | Rule |
|---------|------|
| Free listing | Free events list at **€0** |
| Paid listing (default) | Fixed **credits** per listing; **no** per-ticket commission by default |
| VIP + Business abo | Offline download + CRM/ERP; may use fbx payments → **fewer/zero listing credits**, but **≥ 3%** per transaction always |
| Booster | Organizer raises commission **above 3%** for better search/map rank |

Card processing (Stripe) stays separate and always charged when money moves.

## Competitor snapshot (public pages, 2025-2026)

| Player | Free events | Paid tickets (platform) | Subscription angle | Boost / ads |
|--------|-------------|-------------------------|--------------------|-------------|
| **Eventbrite** | Free to publish | US ~**3.7% + $1.79**/ticket service + **~2.9%** processing (effective often **~8-16%** on cheap tickets) | Pro tools / email caps | Paid ads / promo |
| **Luma** | Free | **5%** + Stripe; **Luma Plus** (~$59/mo annual) → **0%** platform | Plus buys 0% take | Weak vs Eventbrite ads |
| **Meetup** | Organizer **sub required** (~$30+/mo entry, varies) | Organizer keeps ticket; Meetup adds **attendee service fee**; processing via PayPal/Stripe | Sub is the main gate | Pro paid promos |
| **Facebook Events** | Free discovery | Ticketing not the core; Meta monetizes ads/attention | n/a | Ads dominate placement |
| **ClassPass-like** | n/a (inventory B2B) | Marketplace take / wholesale slots | Venue contracts | Rank by inventory deals |

Sources: Eventbrite organizer pricing; Luma pricing / Plus help; Meetup organizer subscription + event fee help. Figures change by country. Recheck before launch pricing UI.

## Soundness verdict

**Sound after the tweaks below.** fbx is closer to Luma’s abo-for-lower-take pattern, but keeps a **floor take rate** when fbx is the payment path, and uses **listing credits** (not a default ticket cut) for non-abo paid events. That avoids Eventbrite’s flat **$1.79** hit on €15-30 sport classes.

### What works

1. **Free events free** matches Eventbrite/Luma and fills the map (needed for fbx discovery).
2. **Credits instead of default ticket cut** is a clear pitch vs Eventbrite on mid/low ticket prices (our sport/wellness band).
3. **≥3% when using fbx payments** is below current code defaults (8-10% in `fee_service`) and near Eventbrite’s *percentage* leg, without their flat fee. Honest if processing is shown separately.
4. **Commission-as-booster** aligns incentive: pay more only when the organizer wants reach. Better than pure ads for a cold-start map if ranking is transparent.

### What breaks without changes

1. **Conflict with shipped Connect fees (8-10%).** Leaving both live confuses Partners. **Decision:** migrate event tickets to `commission_bps` with tier floor (3% abo / 0% non-abo default). Document cutover in subscriptions when implemented.
2. **0% default + free listings = weak unit economics** until abo or booster volume exists. Credits must be priced so a typical paid class listing is cheaper than Eventbrite’s all-in on the first N tickets, then abo wins on volume.
3. **Booster via commission only** can look like pay-to-win and invite race-to-top. Cap visible rank weight, show “boosted” affordance, and keep relevance (distance, tags, freshness) as primary sort keys.
4. **VIP vs Business naming** in [fbx_concept.md](./fbx_concept.md) still drifts from Partner $39 / Business $49 in [subscriptions.md](./subscriptions.md). Monetization copy must use one tier lexicon.

## Market advantages to keep

Lead with these in UI and sales copy:

1. **Map-native sport/wellness discovery** (not generic ticketing). Competitors are calendars or social graphs first.
2. **Cheap-ticket fairness:** no Eventbrite-style large flat fee on small classes.
3. **Abo that sells ERP + offline + lower listing cost**, not “pay monthly for the right to post” like Meetup’s gate.
4. **Optional self-serve visibility** via commission slider, with a hard floor when using fbx checkout.
5. **Credits pack** as prepaid inventory for seasonal organizers who refuse % deals.

## Recommended product tweaks

| Tweak | Why |
|-------|-----|
| Publish a **credit price card** (e.g. N credits / paid listing) before coding checkout | Makes the “vs Eventbrite” claim falsifiable |
| Floor **3% only on fbx-processed** payments; external “pay at door” stays 0% + credits | Avoids taxing cash/door flows organizers already distrust |
| Booster: commission slider **3%→15%** with diminishing rank returns after ~8-10% | Stops arms race; still monetizes demand |
| Rank formula: `relevance * (1 + boost_weight(commission))`, boost_weight capped | Experience First: users still see nearby/fit events |
| Show **two lines** at checkout: processing + platform commission | Trust; matches how Luma explains Stripe |
| Rename marketing “VIP” → existing **Partner** (or redefine Partner once) | One name per thing |

## Open decisions for Jefferson

1. Exact **credits per paid listing** and pack prices (CHF/EUR).
2. Confirm **Partner** vs “VIP” naming in customer copy.
3. Approve **3% floor** only when Connect/fbx payments used (recommended) vs on all paid RSVPs.
4. Max commission for booster (recommend **15%**).
5. Whether Common users can publish paid events (credits) or only Partner/Business.

## Plan impact

Phased PRs should ship **fee model + quote API** before booster UI. Do not build booster ranking on top of the old 8-10% hard-coded percents. See [../plans/events-phased-prs.md](../plans/events-phased-prs.md).
