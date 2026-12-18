# fbx credit packs and annual abo options

Goal: lock one CHF/EUR offer for reach credits and two annual abos so PR-E2 can price SKUs without reopening the model. Anchored to [events-monetization-competitors.md](./events-monetization-competitors.md) and issue [#12](https://github.com/fbxjnotaro/fbx/issues/12). Figures marked **computed** are arithmetic on the guesses below, on competitor public prices (Oct-Dec 2026), or on ECB eurofxref rates for the day of the calc. Not legal advice. Not live Stripe Price IDs.

## Verdict

The **structure is sound**. Sell free listing, credits for time-boxed reach, Business CRM, Partner CRM+ERP+offline sync, choosable commission above a floor, and CRM clients who are not fbx users.

An interrogate pass against set B ([Adversary Opus fee math](bc-54a83d00-e8d8-51ab-825f-f2427a6c7a39)) proved eight breaks. The locks below fix them. **Ship amended set B.**

## Recommended option set (amended B)

| SKU | What it is | CHF | EUR |
|-----|------------|-----|-----|
| Credit unit | 7-day map+feed boost on one event (Sponsored) | n/a | n/a |
| Pack **Starter** | 3 credits | **24** | **26** |
| Pack **Season** | 25 credits | **149** | **160** |
| Abo **Business** (annual) | CRM + fbx checkout + commission control; **1 business max** | **390** | **420** |
| Abo **Partner** (annual) | Business features + light ERP + offline app with sync; up to **3** businesses | **790** | **850** |

EUR list prices are CHF / 0.9293 rounded (**computed** from ECB eurofxref CHF rate on 2026-12-18). Checkout currency follows the business country. A Swiss business cannot pick EUR to undercut CHF.

| Rule | Value |
|------|-------|
| Listing | Always free (free and paid) |
| Credit grants on abo | **0** (abo sells CRM/ERP/offline and the fee floor, not free reach) |
| Floor on fbx-found buyers | **3%** (300 bps) |
| Attribution | **First-touch sticky 12 months.** A buyer first seen via fbx map/feed/search stays on the fbx-found floor for 12 months even if the studio later adds them to CRM. |
| Floor on own CRM / invited members (not sticky fbx-found) | **0%** platform (Stripe only) |
| Membership-plan fee (abo) | **0%** platform, same as own-CRM floor |
| Membership-plan fee (non-abo) | **5%** (same ladder as non-abo tickets) |
| External / door pay | **0%** platform |
| Organizer may raise commission | Up to **15%** (1500 bps), Sponsored label, boost share always `included` |
| Non-abo fbx checkout | **5%** floor (Luma Free ladder) |
| `fees_collector` | **stripe** (organizer pays processing) |
| Monthly abo billing | Optional at **+15%** versus annual price divided by 12 |
| Business stacking | **Forbidden.** One Business abo per owner, one business. Second business requires Partner. |

Drop the middle Studio pack. Two packs only.

## Why amended B

Three pack/abo shapes were scored earlier. Opus Phase F then broke the first B lock on attribution, FX, grants, tier stacking, plan fees, and all-in cost. Amended B keeps the same CHF abo and pack CHF prices, and changes the rules that leaked margin or lied about competitors.

| Change | Why |
|--------|-----|
| Sticky 12-month attribution | Without it, monthly class buyers move to 0% after one CRM import. At 12 purchases/customer/yr the doc's CHF 360 found-commission becomes CHF 30 (**computed**, 92% loss). |
| Plan fee 0% on abo | Core today takes 10% on every plan. That contradicts own-CRM 0% and overtakes the Partner abo above ~CHF 658 MRR (**computed**). |
| EUR = CHF/0.9293, currency = country | Prior EUR list undercut CHF by 13-15% at live FX (**computed**). Partner EUR checkout saved a Swiss studio ~CHF 112/yr. |
| Grants = 0 | At 8 boosts/yr, Partner still bought 0 packs under B with 2 grants/mo (**computed**). Abo value is CRM/ERP/offline + fee floor. |
| No stacked Business | 2x Business = CHF 780 vs Partner CHF 790 with ERP, offline, and a third slot (**computed**). |
| Non-abo 5% | Prior 8% matched "fbx today" and sat 3 points above Luma Free (**computed**). |
| All-in studio table | Marginal "3% + Stripe = 7.1%" hid abo cost. Partner all-in on the reference studio is ~10.5% of gross (**computed**). |

## Feature split (locked)

| Capability | Business | Partner |
|------------|----------|---------|
| CRM: register own clients (email/phone); clients need not be fbx users | yes | yes |
| Calendar / classes / paid events | yes | yes |
| fbx checkout (Connect) | yes | yes |
| Choose commission >= floor for Sponsored rank | yes | yes |
| Light ERP (members, plans, requests, payouts) | no | yes |
| Offline desktop/tablet with sync | no | yes |
| Businesses owned | **1** | up to **3** |

Name tiers **Business** and **Partner** in UI. Drop VIP.

## Pack math (**computed**)

| Pack | Credits | CHF | EUR | CHF / credit | vs Starter unit |
|------|---------|-----|-----|--------------|-----------------|
| Starter | 3 | 24 | 26 | 8.00 | n/a |
| Season | 25 | 149 | 160 | 5.96 | **25%** cheaper per credit |

Who buys packs: every organizer who wants Sponsored reach, including abo holders. Packs never gate listing.

## Studio year example (**computed**, Partner, amended B)

Assumptions: CHF billing; 40 fbx-found tickets/month at 25; 20 non-sticky CRM tickets/month; 8 boosts/year bought as packs; Partner abo; sticky rule keeps the 480 found tickets on 3%.

| Line | CHF / year |
|------|------------|
| Partner abo | 790 |
| Packs (8 boosts) | **72** as 3x Starter, or **149** as one Season |
| Commission fbx-found (480x25x3%) | 360 |
| Commission CRM non-sticky (240x25x0%) | 0 |
| Plan fee on abo members | 0 |
| **fbx revenue (abo + commission + Season pack)** | **1299** |

Weekly boosts (52/year): buy ~two Season packs + leftover ~ **322** packs -> **~1472** total to fbx (**computed** 790+360+322).

If `fees_collector` were `application`, 3% on a CHF 25 Swiss-card ticket loses money (app fee 0.75, Stripe ~1.03, net ~**-0.28**, **computed**). Keep `fees_collector: stripe`.

## vs competitors

### Marginal fee on ticket 25 (processing included where published)

| Offer | Fixed organizer cost | Fees on ticket 25 | Read for fbx |
|-------|----------------------|-------------------|--------------|
| Eventfrog Free CH | 0 | 0% up to CHF 50 | Listing must stay free |
| Eventfrog Premium | ~CHF 24.90 / event | ticket fees separate | Starter pack CHF anchor |
| Luma Free | 0 | ~9% (5% + Stripe) | Non-abo ladder target |
| Luma Plus | $59-69 / mo | Stripe only | Win on CRM/ERP/offline, not fee parity |
| Meetup Standard | from ~$30 / mo | guest fees on cheap tickets | fbx lists without a sub |
| Eversports | €49-249 / mo + setup | own customers = payment fee; marketplace +25% (cap €75) | Own-CRM 0% + sticky found floor |
| Ticketcorner.Light | n/a | own shop ~6%; channels ~14% | Channel split story |
| fbx today | $39+$49 / mo | 8% + Stripe ~12% on CHF 25 | Replace with this set |
| **fbx amended B** | CHF 390 or 790 / yr | 3% + Stripe on sticky fbx-found; Stripe only on CRM; non-abo 5% + Stripe | Sell CRM / ERP / offline |

### All-in on the reference studio (**computed**)

Studio: 720 tickets x CHF 25 = CHF 18000 gross. Stripe CH card on all ~CHF 738. Luma USD converted at ECB 2026-12-18 (1 USD = CHF 0.8682).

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

Partner is **not** cheaper than Luma Plus on fees. At live FX, Partner abo CHF 790 is above Luma Plus $69/mo (~CHF 719/yr, **computed**). Studio premium vs Plus $69 is about **CHF 431** all-in (**computed** 1888-1457), not the old mixed-currency +322. Sell Partner on CRM, ERP, offline sync, and map audience.

Sources: public pricing pages in [events-monetization-competitors.md](./events-monetization-competitors.md); ECB eurofxref daily for FX. Recheck before UI freeze.

## Rejected choices

| Choice | Why reject |
|--------|------------|
| Credits to list paid events | Eventfrog/Eventbrite list free; hurts import outreach |
| Three packs (Starter/Studio/Season) | Middle SKU adds copy without a distinct job |
| Abo credit grants | Even 2/mo leaves 8-boost studios at 0 pack spend |
| Own-CRM floor = 3% with no sticky rule | Either punishes own members or leaks found commission via CRM import |
| EUR list ~7% under CHF with free currency pick | Swiss studios pay EUR and undercut the CHF SKU |
| Stacked Business abos | 2x Business undercuts Partner by CHF 10 while skipping ERP/offline |
| Non-abo 8% | Same as today's Partner ticket take; 3 points above Luma Free |
| Sell abo on beating Luma fees | All-in Partner costs more than Plus; false claim |

## Still open (implementation, not price list)

1. Offline sync entity set and conflict rules (Partner only).
2. TWINT before CH launch.
3. Replace Core `$39` / `$49` USD Prices with these annual CHF/EUR SKUs.
4. Exact sticky storage (`first_touch_source`, `found_until`) on membership and ticket rows in PR-E2.

## Plan impact

PR-E2 takes this table as the fee/credits defaults, including sticky attribution and plan-fee 0% on abo. PR-E6 uses the 15% cap and Sponsored chrome. See [plans/events-phased-prs.md](../plans/events-phased-prs.md) and [#12](https://github.com/fbxjnotaro/fbx/issues/12).
