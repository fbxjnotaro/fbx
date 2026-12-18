# fbx credit packs and annual abo options

Goal: lock one CHF/EUR offer for reach credits and two annual abos so PR-E2 can price SKUs without reopening the model. Anchored to [events-monetization-competitors.md](./events-monetization-competitors.md) and issue [#12](https://github.com/fbxjnotaro/fbx/issues/12). Figures marked **computed** are arithmetic on the guesses below, on competitor public prices (Oct-Dec 2026), or on ECB eurofxref rates for the day of the calc. Not legal advice. Not live Stripe Price IDs.

## Verdict

The **structure is sound**. Sell free listing, credits for time-boxed reach, Business CRM, Partner CRM+ERP+offline sync, choosable commission above a floor, and CRM clients who are not fbx users.

Interrogate passes:

- [Adversary Opus fee math](bc-54a83d00-e8d8-51ab-825f-f2427a6c7a39): eight findings kept. Fixed in amended B (merged in #13).
- [Adversary Gemini fee math](bc-ec50f617-ba42-5af6-a004-0176667724f8): ten claims. Against amended B, Phase F **kept** credit/commission cannibalization, external free-rider bypass, and Partner multi-biz underpricing. **Dropped** FX, grants, Luma mix, grant-slot saturation, and first-touch CRM leak (already fixed). Core gaps stay E2 work.

**Ship amended B2** below.

## Recommended option set (amended B2)

| SKU | What it is | CHF | EUR |
|-----|------------|-----|-----|
| Credit unit | 7-day **map-pin** Sponsored highlight on one event | n/a | n/a |
| Pack **Starter** | 3 credits | **24** | **26** |
| Pack **Season** | 25 credits | **149** | **160** |
| Abo **Business** (annual) | CRM + fbx checkout + commission control; **1 business** | **390** | **420** |
| Abo **Partner** (annual) | Business features + light ERP + offline sync; **1 business included** | **790** | **850** |
| Partner add-on | Each extra business (max 2 add-ons, 3 total) | **290** | **310** |

EUR list prices are CHF / 0.9293 rounded (**computed** from ECB eurofxref CHF rate on 2026-12-18). Checkout currency follows the business country. A Swiss business cannot pick EUR to undercut CHF.

| Rule | Value |
|------|-------|
| Listing | Always free (free and paid) |
| Credit grants on abo | **0** |
| Credit surface | Credits buy **map-pin** highlight only. They do **not** buy feed rank. |
| Feed rank boost | Only `commission_bps` above floor. Sponsored label. Share always `included`. |
| Credit cost by checkout | Free RSVP or fbx checkout: **1 credit** / window. **External/door paid** link: **3 credits** / window. |
| Floor on fbx-found buyers | **3%** (300 bps) |
| Attribution | **First-touch sticky 12 months** even after CRM import. |
| Floor on own CRM / invited (not sticky) | **0%** platform (Stripe only) |
| Membership-plan fee (abo) | **0%** |
| Membership-plan fee (non-abo) | **5%** |
| External / door pay | **0%** platform (reach costs 3x credits instead) |
| Commission cap | **15%** (1500 bps) |
| Non-abo fbx checkout | **5%** |
| `fees_collector` | **stripe** only. With `application` plus Connect 0.25% payout fee, Swiss cards **never** break even at any ticket price (**computed**). |
| Monthly abo billing | Optional at **+15%** versus annual / 12 |
| Business stacking | **Forbidden.** One Business abo, one business. |
| Partner multi-biz | Base includes 1 business. Add-ons **CHF 290 / EUR 310** each (max 2). |

Drop the middle Studio pack. Two packs only.

## Why B2 (Gemini survivors)

| Change | Why |
|--------|-----|
| Credits = map pin only; commission = feed rank | At CHF 5.96/credit, a +12% commission boost exceeds one Season credit after **2** tickets on CHF 25 (**computed**). Same-surface pricing leaves commission boost to adverse selection. |
| External paid boost = 3 credits | Partner + Eventfrog Free external + 1x credits cut organizer cost ~50% and wipe fbx ticket commission (**computed** Path B). 3x raises eight external boosts to 24 credits (~one Season) so free-rider path still pays for reach. |
| Partner +CHF 290 per extra business | Flat 790 for 3 businesses is CHF 263/biz vs Business CHF 390 (**computed**). Three locations: 790+580=**1370** vs 3x Business forbidden anyway; vs prior flat Partner, add-ons restore per-seat price. |
| `application` never breaks even | Competitor doc "under CHF 300" omitted 0.25% payout fee. Marginal slope stays negative at every price (**computed**). |

Opus fixes kept: sticky attribution, plan fee 0%, FX-honest EUR, grants 0, no stacked Business, non-abo 5%, all-in table.

## Feature split (locked)

| Capability | Business | Partner |
|------------|----------|---------|
| CRM: register own clients (email/phone); clients need not be fbx users | yes | yes |
| Calendar / classes / paid events | yes | yes |
| fbx checkout (Connect) + ticket payouts | yes | yes |
| Choose commission >= floor for **feed** Sponsored rank | yes | yes |
| Light ERP (members, plans, requests, membership reporting) | no | yes |
| Offline desktop/tablet with sync | no | yes |
| Businesses owned | **1** | 1 + up to **2** add-ons |

Name tiers **Business** and **Partner** in UI. Drop VIP.

## Pack math (**computed**)

| Pack | Credits | CHF | EUR | CHF / credit | vs Starter unit |
|------|---------|-----|-----|--------------|-----------------|
| Starter | 3 | 24 | 26 | 8.00 | n/a |
| Season | 25 | 149 | 160 | 5.96 | **25%** cheaper per credit |

Who buys packs: every organizer who wants map Sponsored reach, including abo holders. Packs never gate listing.

## Studio year example (**computed**, Partner, B2)

Assumptions: CHF billing; 40 fbx-found tickets/month at 25; 20 non-sticky CRM tickets/month; 8 **fbx-checkout** map boosts/year; Partner abo (1 business); sticky keeps 480 found tickets on 3%.

| Line | CHF / year |
|------|------------|
| Partner abo | 790 |
| Packs (8 boosts at 1x) | **72** as 3x Starter, or **149** as one Season |
| Commission fbx-found (480x25x3%) | 360 |
| Commission CRM non-sticky | 0 |
| Plan fee on abo members | 0 |
| **fbx revenue (abo + commission + Season)** | **1299** |

If those 8 boosts were **external** paid links: 24 credits -> one Season (**149**) still, but ticket commission stays 0 unless they use fbx checkout. Free-rider Path B no longer gets map reach for free relative to packs.

Weekly fbx-checkout boosts (52/year): ~two Season + leftover ~ **322** packs -> **~1472** (**computed** 790+360+322).

## vs competitors

### Marginal fee on ticket 25 (processing included where published)

| Offer | Fixed organizer cost | Fees on ticket 25 | Read for fbx |
|-------|----------------------|-------------------|--------------|
| Eventfrog Free CH | 0 | 0% up to CHF 50 | Listing free; external boost costs 3 credits |
| Eventfrog Premium | ~CHF 24.90 / event | ticket fees separate | Starter pack CHF anchor |
| Luma Free | 0 | ~9% (5% + Stripe) | Non-abo ladder target |
| Luma Plus | $59-69 / mo | Stripe only | Win on CRM/ERP/offline, not fee parity |
| Meetup Standard | from ~$30 / mo | guest fees on cheap tickets | fbx lists without a sub |
| Eversports | €49-249 / mo + setup | own customers = payment fee; marketplace +25% (cap €75) | Sticky found floor copies acquisition window |
| Ticketcorner.Light | n/a | own shop ~6%; channels ~14% | Channel split story |
| fbx today | $39+$49 / mo | 8% + Stripe ~12% on CHF 25 | Replace with this set |
| **fbx B2** | CHF 390 or 790+add-ons / yr | 3% + Stripe on sticky fbx-found; Stripe only on CRM; non-abo 5% | Sell CRM / ERP / offline |

### All-in on the reference studio (**computed**)

Studio: 720 tickets x CHF 25 = CHF 18000 gross. Stripe CH card on all ~CHF 738. Luma USD at ECB 2026-12-18 (1 USD = CHF 0.8682).

| Offer | Organizer cost CHF/yr | % of gross |
|-------|----------------------|------------|
| Eventfrog Free + 8 Premium promos | 199 | 1.1% |
| Eventfrog Pro fees only | 1001 | 5.6% |
| Luma Plus $59/mo + Stripe | 1353 | 7.5% |
| Luma Plus $69/mo + Stripe | 1457 | 8.1% |
| **fbx Business** (abo 390 + 3% on 480 found + Stripe) | 1488 | 8.3% |
| Luma Free 5% + Stripe | 1638 | 9.1% |
| **fbx Partner** (abo 790 + 3% on 480 found + Stripe) | 1888 | 10.5% |
| Ticketcorner.Light mix | 2040 | 11.3% |
| fbx non-abo 5% + Stripe | ~1638 | ~9.1% |

Partner is **not** cheaper than Luma Plus on fees. Sell Partner on CRM, ERP, offline sync, and map audience.

Sources: public pricing pages in [events-monetization-competitors.md](./events-monetization-competitors.md); ECB eurofxref daily for FX. Recheck before UI freeze.

## Rejected choices

| Choice | Why reject |
|--------|------------|
| Credits to list paid events | Eventfrog/Eventbrite list free; hurts import outreach |
| Three packs | Middle SKU has no distinct job |
| Abo credit grants | Zero pack spend for normal boost cadence |
| Same-surface credit + commission boost | Credits win on any event with more than a few ticket sales |
| 1x credits on external paid events | Eventfrog Free free-rider wipes fbx ticket take |
| Flat Partner for 3 businesses | CHF 263/biz undercuts Business CHF 390 |
| `fees_collector: application` | Never breaks even on Swiss cards once payout fee is included |
| Sell abo on beating Luma fees | All-in Partner costs more than Plus |

## Still open (implementation, not price list)

1. Offline sync entity set and conflict rules (Partner only).
2. TWINT before CH launch.
3. Replace Core `$39` / `$49` USD Prices with these annual CHF/EUR SKUs and Partner add-on Price.
4. Sticky storage (`first_touch_source`, `found_until`) on membership and ticket rows in PR-E2.
5. Core E2 gaps (probe, not price math): add Business role or checkout eligibility for non-Partner; pass plan `currency`; stop hardcoding `"usd"`; set `fees_collector: stripe` on Connect v2; ban `on_top` boost display; guest/phone CRM paths; read `commission_bps` at checkout.

## Plan impact

PR-E2 takes this table as the fee/credits defaults (sticky attribution, plan-fee 0%, credit surfaces, 3x external boost). PR-E6 uses commission-only feed rank and map-pin credit chrome. See [plans/events-phased-prs.md](../plans/events-phased-prs.md) and [#12](https://github.com/fbxjnotaro/fbx/issues/12).
