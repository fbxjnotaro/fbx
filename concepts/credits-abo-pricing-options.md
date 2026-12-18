# fbx credit packs and annual abo options

Goal: lock one CHF/EUR offer for reach credits and two annual abos so PR-E2 can price SKUs without reopening the model. Anchored to [events-monetization-competitors.md](./events-monetization-competitors.md) and issue [#12](https://github.com/fbxjnotaro/fbx/issues/12). Figures marked **computed** are arithmetic on the guesses below or on competitor public prices (Oct-Dec 2026). Not legal advice. Not live Stripe Price IDs.

## Verdict

The **structure is sound**. Sell free listing, credits for time-boxed reach, Business CRM, Partner CRM+ERP+offline sync, choosable commission above a floor, and CRM clients who are not fbx users. That matches how Eventfrog sells promos, how Luma sells a fee-lowering abo, and how Eversports/Ticketcorner split own vs marketplace buyers.

The **draft three-pack ladder with heavy abo grants is not sound**. A Partner grant of 5 credits/month is 60 credits/year (**computed**). A studio that boosts eight times a year never buys a pack. Cut grants and ship two packs.

**Ship set B (Lean reach + annual CRM/ERP)** below. Use it for Stripe SKUs and billing copy until Jefferson overrides a line item.

## Recommended option set

| SKU | What it is | CHF | EUR |
|-----|------------|-----|-----|
| Credit unit | 7-day map+feed boost on one event (Sponsored) | - | - |
| Pack **Starter** | 3 credits | **24** | **22** |
| Pack **Season** | 25 credits | **149** | **139** |
| Abo **Business** (annual) | CRM + fbx checkout + commission control | **390** | **360** |
| Abo **Partner** (annual) | Business + light ERP + offline app with sync + up to 3 businesses | **790** | **730** |

| Rule | Value |
|------|-------|
| Listing | Always free (free and paid) |
| Business credit grant | **1**/month, expires end of month |
| Partner credit grant | **2**/month, expires end of month |
| Floor on fbx-found buyers | **3%** (300 bps) |
| Floor on own CRM / invited members | **0%** platform (Stripe only) |
| External / door pay | **0%** platform |
| Organizer may raise commission | Up to **15%** (1500 bps), Sponsored label, boost share always `included` |
| Non-abo fbx checkout | **8%** floor (same ladder idea as Luma Free) |
| `fees_collector` | **stripe** (organizer pays processing) |
| Monthly abo billing | Optional at **+15%** versus annual price divided by 12 |

Drop the middle **Studio** pack. Two packs match Eventfrog's "try one promo vs buy a season of reach" without a third price to explain.

## Why this beats the alternatives

Three option sets were scored with the same studio year (40 fbx-found tickets/month at CHF 25, 20 CRM tickets/month, 8 boosts/year). Script: `python3` fee math under `/tmp/interrogate-pricing/` during the pricing pass.

| Set | Packs | Business / Partner CHF/yr | Partner grants/yr | Studio year to fbx (abo+commission+packs, **computed**) | Problem |
|-----|-------|---------------------------|-------------------|----------------------------------------------------------|---------|
| A Draft | 3 / 10 / 30 @ 24 / 69 / 179 | 390 / 790 | 60 | **1150** (0 pack spend) | Grants kill pack revenue |
| **B Lean (ship)** | 3 + 25 @ 24 / 149 | 390 / 790 | **24** | **1150** at 8 boosts; packs appear when boosts exceed grants | Best balance |
| C Premium | 2 / 8 / 24 @ 24 / 79 / 199 | 490 / 990 | 72 | **1410** | Priced like Eversports without their marketplace density |

Set B keeps Partner annual (**790**) under Luma Plus at $69/mo (**$828**/yr, **computed** 69x12) on the fixed fee alone. The organizer still pays **3%** on fbx-found tickets (360/yr in the scenario, **computed** 480x25x0.03). That **+322** vs Luma's 0% platform fee (**computed** 1150-828) is the CRM/ERP/offline premium. Do not market Partner as a cheaper Luma.

Eventfrog Free lists at 0 and sells tickets to CHF 50 at 0%. Eight Eventfrog Premium placements ~ **CHF 199** (**computed** 8x24.90). fbx Starter at CHF 24 sits on that promo rung. Credits stay optional reach.

## Feature split (locked)

| Capability | Business | Partner |
|------------|----------|---------|
| CRM: register own clients (email/phone); clients need not be fbx users | yes | yes |
| Calendar / classes / paid events | yes | yes |
| fbx checkout (Connect) | yes | yes |
| Choose commission >= floor for Sponsored rank | yes | yes |
| Light ERP (members, plans, requests, payouts) | no | yes |
| Offline desktop/tablet with sync | no | yes |
| Businesses owned | 1 | up to 3 |

Name tiers **Business** and **Partner** in UI. Drop VIP.

## Pack math (**computed**)

| Pack | Credits | CHF | EUR | CHF / credit | vs Starter unit |
|------|---------|-----|-----|--------------|-----------------|
| Starter | 3 | 24 | 22 | 8.00 | - |
| Season | 25 | 149 | 139 | 5.96 | **25%** cheaper per credit |

Who buys packs: Common organizers, non-abo sellers, and abo holders who boost more than their monthly grant. Packs never gate listing.

## Studio year example (**computed**, recommended set, Partner)

Assumptions: CHF; 40 fbx-found tickets/month at 25; 20 CRM tickets/month; 8 boosts/year; Partner abo; grants cover the boosts.

| Line | CHF / year |
|------|------------|
| Partner abo | 790 |
| Packs | 0 |
| Commission fbx-found (480x25x3%) | 360 |
| Commission CRM (240x25x0%) | 0 |
| **fbx revenue** | **1150** |

Same mix with weekly boosts (52/year): grants 24, buy ~28 credits -> about one Season + one Starter ~ **173** packs -> **~1323** total to fbx (**computed**).

If `fees_collector` were `application`, 3% on a CHF 25 Swiss-card ticket loses money (app fee 0.75, Stripe ~1.03, net ~**-0.28**, **computed**). Keep `fees_collector: stripe`.

## vs competitors (ticket 25)

| Offer | Fixed organizer cost | Fees on ticket 25 | Read for fbx |
|-------|----------------------|-------------------|--------------|
| Eventfrog Free CH | 0 | 0% up to CHF 50 | Listing must stay free |
| Eventfrog Premium | ~CHF 24.90 / event | ticket fees separate | Starter pack anchor |
| Luma Plus | $59-69 / mo | Stripe only | Win on CRM/ERP/offline, not 0% fees |
| Meetup Standard | from ~$30 / mo | guest fees on cheap tickets | fbx lists without a sub |
| Eversports | €49-249 / mo + setup | own customers = payment fee; marketplace +25% (cap €75) | Copy the own-CRM 0% floor |
| Ticketcorner.Light | - | own shop ~6%; channels ~14% | Same channel split story |
| fbx today | $39+$49 / mo | 8% + Stripe ~12% on CHF 25 | Replace with this set |
| **fbx recommended** | CHF 390 or 790 / yr | 3% + Stripe on fbx-found; Stripe only on CRM | Sell CRM / ERP / offline |

Sources: public pricing pages cited in [events-monetization-competitors.md](./events-monetization-competitors.md). Recheck before UI freeze.

## Rejected choices

| Choice | Why reject |
|--------|------------|
| Credits to list paid events | Eventfrog/Eventbrite list free; hurts import outreach |
| Three packs (Starter/Studio/Season) | Middle SKU adds copy without a distinct job |
| Partner grant 5/mo | 60 credits/yr zero out pack sales for normal use |
| Own-CRM floor = 3% | Punishes studios for members they already have |
| Sell abo on beating Luma fees | Partner year + 3% costs more than Plus; false claim |
| Checkout abo-only at launch | Blocks Common organizers; use 8% ladder instead |

## Still open (implementation, not price list)

1. Offline sync entity set and conflict rules (Partner only).
2. CHF+EUR+TWINT before CH launch.
3. Replace Core `$39` / `$49` USD Prices with these annual CHF/EUR SKUs.
4. Membership-plan fee after ticket cutover (today 10% in [subscriptions.md](./subscriptions.md)).

## Plan impact

PR-E2 takes this table as the fee/credits defaults. PR-E6 uses the 15% cap and Sponsored chrome. See [plans/events-phased-prs.md](../plans/events-phased-prs.md) and [#12](https://github.com/fbxjnotaro/fbx/issues/12).
