# fbx - Event monetization vs competitors

Explanation doc. Product field hooks: [events-schema-i18n.md](./events-schema-i18n.md). Subscriptions today: [subscriptions.md](./subscriptions.md). Phased work: [../plans/events-phased-prs.md](../plans/events-phased-prs.md).

Competitor prices from each platform's pricing or help pages (read Oct–Dec 2026). Figures marked **computed** are our arithmetic. Not legal advice.

Deep working notes (fee math, code line refs): Project store `internal/events-monetization-competitors-draft.md` from [Events monetization competitors](bc-1fa7647e-4c45-5b9b-87ae-a7f7ac21926c).

## Jefferson's ask (baseline)

| Surface | Rule |
|---------|------|
| Free listing | Free events list at €0 / CHF 0 |
| Paid listing (default) | Fixed **credits** per listing; **0%** ticket commission by default |
| VIP + Business abo | Offline + CRM/ERP; may use fbx payments → fewer/zero listing credits; **≥ 3%** per transaction |
| Booster | Organizer raises commission **above 3%** for better search/map rank |

## Verdict

**Partly sound.** Keep free listings, abo-lowered take, and optional commission-for-rank. Change three parts before coding money UI.

1. **Listing credits for paid events are the weak point in CH.** No major ticketing platform charges per listing. Eventfrog (Swiss calendar) lists free and sells tickets up to CHF 50 at **0%**. Credits should buy **reach**, not the right to list.
2. **3% is margin only if the organizer pays Stripe** (`fees_collector: stripe` on Connect Accounts v2). If fbx pays Stripe, 3% loses money on Swiss cards under CHF 300 (**computed**). Core does not set this yet. Decide before the first live Connect account.
3. **Commission ranking needs a “Sponsored” / “Patrocinado” label** next to each boosted result (UCPD Annex I point 11a; Omnibus recital 20 names increased commission as paid ranking). Boost must not raise the buyer price via `on_top`. Free events cannot boost via commission alone.

Sell the abo on ERP, CRM, offline, and sport/wellness audience. Do not sell it on beating Luma Plus fees (Plus is $59–69/mo at 0%; fbx abo stack is ~$88/mo + 3%).

## Competitor snapshot

Reference ticket = **25** in local currency. Fees include processing where the platform publishes it.

| Platform | Free events | Fees on a 25 ticket (computed) | Notes |
|----------|-------------|-------------------------------|-------|
| Eventbrite US | free | ~14% (3.7% + $1.79 + processing) | buyer pays by default |
| Luma Free | free | ~9% (5% + Stripe) | organizer absorbs |
| Luma Plus | free | ~4% (Stripe only) | $59–69/mo |
| Meetup | free host only on tiny Starter | guest fee heavy on cheap tickets | organizer sub required to scale |
| Eventfrog CH | free | 0% up to CHF 50 (Free model); Plus/Pro ~4–6% | promotions from ~CHF 24.90/event |
| Ticketcorner.Light CH | small free-ticket fee | own shop ~6%; their channels ~14% | channel split |
| Eversports DACH | n/a (studio) | payment fee on own customers; **+25%** (cap €75) on marketplace new customers | channel split |
| fbx today Partner | free | 8% + Stripe ~12% on CHF 25 | env-driven |
| fbx proposed abo | free | 3% + Stripe ~7% on CHF 25 | if organizer pays Stripe |

Sources: Eventbrite / Luma / Meetup / Eventfrog / Ticketcorner / Eversports public pricing pages. Recheck before launch UI.

## Recommended adjusted model

| Rule | Behavior |
|------|----------|
| Listing | **Always free** (free and paid). Matches Eventfrog/Eventbrite. Feeds the import outreach story. |
| Credits | Buy **time-boxed reach** (boost window) for any event, including free/external. Optional free first boost when claiming an imported event. |
| fbx checkout + abo | Floor **≥ 3%** on buyers fbx found (feed/map/search). Prefer a **lower floor** on own CRM / invited members (Ticketcorner/Eversports pattern). |
| Booster | Organizer sets `commission_bps` above floor (cap guess 1500 bps). Rank weight from `commission_bps - floor`. **Sponsored** label. Cap boosted slots (guess 1 in 5). Quality gate later. |
| Buyer price | All-in price on cards/pins/checkout. Boost share always `included`, never passed via `on_top`. |
| Stripe | Prefer `fees_collector: stripe` so 3% is real margin. Price checkout in **CHF/EUR**; add TWINT for CH. |
| Legacy Core | Replace 8%/10% role env fees with floor/cap + per-event `commission_bps`. Membership-plan 10% needs an explicit decision. |

## Market advantages to print

1. Listing always free. Credits buy reach.
2. Higher take mainly when fbx brings the buyer (if own-customer floor lands).
3. Boost costs nothing unless tickets sell through fbx (pay-per-sale commission).
4. Price shown is price paid.
5. Map-native sport/wellness + ERP/offline for studios (not pure ticketing).

## Open decisions for Jefferson

1. Accept **credits-for-reach** (recommended) vs keep credits-to-list paid events.
2. `fees_collector: stripe` vs `application` (irreversible per Connect account).
3. Own-customer floor: same 3%, or lower.
4. Credit pack price and what one credit buys (days / slots / map highlight).
5. Boost cap (bps) and max boosted feed share.
6. Membership-plan fee after ticket cutover (today 10%).
7. Can non-abo sellers use fbx checkout at a higher rate (Luma Free–style ladder)?
8. One tier name: VIP vs Partner.
9. CHF/EUR + TWINT before CH launch.

## Plan impact

Ship fee policy + `fees_collector` decision in **PR-E2** before booster UI (**E6**). Do not build booster ranking on hard-coded 8–10%. Add Sponsored copy in all five locales with E6.
