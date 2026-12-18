# fbx — Credits packs and annual abo options

Concrete **CHF / EUR guesses** for credit packs and two annual abos. Anchored to [events-monetization-competitors.md](./events-monetization-competitors.md). Implements the open pricing questions in [#12](https://github.com/fbxjnotaro/fbx/issues/12). Not legal advice; not Stripe live prices.

**Assumptions (recommended defaults from the competitor doc):** listing is always free; credits buy **reach** (time-boxed boost), not the right to list; abo sellers using fbx checkout face a floor of **≥ 3%** on fbx-found buyers; boost above floor is optional and labeled **Sponsored**. FX: treat **CHF ≈ EUR ≈ 1:1** for planning; publish both currencies at launch.

Legacy monthly stack in [subscriptions.md](./subscriptions.md) (Partner **$39**/mo + Business **$49**/mo ≈ **$88**/mo) is the comparison baseline to beat on **value**, not on beating Luma Plus fees.

---

## What one credit buys (proposal)

| Unit | Proposal | Rationale |
|------|----------|-----------|
| **1 credit** | **7-day** map + feed **boost window** on **one** event (Sponsored) | Matches Eventfrog “premium visibility” as a paid reach choice, not a listing fee |
| Free events | May spend credits for boost | Commission-only boost does not apply when there is no ticket |
| Paid + fbx checkout | Boost may also raise `commission_bps` above floor (pay-per-sale) | Credits = guaranteed window; commission = rank weight while selling |
| Abo bonus | Business / Partner get a small monthly credit grant (below) | Softens pack pressure for paying studios |

Open: exact days (3 / 7 / 14) and whether one credit = one slot or one calendar week.

---

## Credit pack sale options (2–3)

Anchor: Eventfrog Premium visibility ≈ **CHF 24.90** / event; web/app placements from ≈ **CHF 29.90**; app highlight from ≈ **CHF 79.90** (public Eventfrog promos, late 2026).

| Pack | Credits | CHF | EUR | Effective / credit | vs Eventfrog |
|------|---------|-----|-----|--------------------|--------------|
| **Starter** | 3 | **24** | **22** | ~CHF 8.00 | ~1× Premium visibility; try-before-scale |
| **Studio** | 10 | **69** | **64** | ~CHF 6.90 | ~2.3× Eventfrog Premium for ~10 weeks of boost |
| **Season** | 30 | **179** | **165** | ~CHF 5.97 | Best unit price; ~full season of weekly boosts |

**Computed** savings vs buying Starter repeatedly: Studio ≈ **14%** cheaper per credit; Season ≈ **25%**.

**Who buys packs:** Common organizers and anyone without an abo; abo holders top up after monthly grant runs out. Packs never unlock listing (already free).

**Optional abo grants (guess):** Business **2 credits / month**; Partner **5 credits / month** (unused expire end of month — decide separately).

---

## Annual abos (two tiers)

Rename clarity for [#12](https://github.com/fbxjnotaro/fbx/issues/12) open decision #8: ship **Business** and **Partner** (drop VIP in UI copy). Both are **annual** list prices below; monthly billing optional at ~+15% annualized.

### Feature split

| Capability | **Business** | **Partner** |
|------------|--------------|-------------|
| CRM — register **own clients** (email / phone); clients **need not** be fbx users | yes | yes |
| Light calendar / class / paid-event tools | yes | yes |
| fbx checkout (Connect) | yes | yes |
| Choose commission ≥ floor for rank boost | yes | yes |
| Light ERP (members, plans, requests, payouts) | — | yes |
| Offline desktop / tablet app **with sync** | — | yes |
| Businesses owned | 1 | up to **3** (today’s Core limit) |
| Monthly credit grant (guess) | 2 | 5 |

### List prices (guess)

| Abo | Annual CHF | Annual EUR | ≈ / month | vs today’s $88/mo stack |
|-----|------------|------------|-----------|-------------------------|
| **Business** (CRM) | **390** | **360** | ~CHF 32.50 | Far below Partner+Business monthly; sells CRM + checkout |
| **Partner** (CRM + ERP + offline sync) | **790** | **730** | ~CHF 65.80 | Still under ~$88/mo if USD≈CHF; sells ERP + offline |

**Computed** monthly equivalents use ÷12. No VAT included; CH/EU VAT on top at checkout.

### Commission ladder (both abos)

| Buyer attribution | Floor (guess) | Organizer may raise |
|-------------------|---------------|---------------------|
| fbx-found (map / feed / search) | **3%** (300 bps) | up to **15%** (1500 bps) for Sponsored rank |
| Own CRM / invited member | **0–1%** (prefer **0%** + Stripe only) | optional boost still allowed with label |
| External / door pay | **0%** platform | n/a |

Prefer `fees_collector: stripe` so the 3% floor is real margin ([events-monetization-competitors.md](./events-monetization-competitors.md)).

---

## vs competitors (same reference ticket = 25)

| Offer | Organizer fixed cost | Fees on ticket 25 (platform + processing where published) | Notes for fbx |
|-------|----------------------|-------------------------------------------------------------|---------------|
| Eventfrog Free CH | 0 | **0%** up to CHF 50 | Credits must stay optional reach |
| Eventfrog promo | ~CHF 24.90 / event | ticket fees separate | Starter pack ≈ same cash outlay |
| Luma Plus | $59–69 / mo | Stripe only (~4%) | fbx abo is cheaper annually than 12× Plus **if** sold on CRM/ERP, not 0% fees |
| Meetup Standard | from ~$30 / mo | guest fees heavy on cheap tickets | fbx listing free without sub |
| Eversports | €49–249 / mo + setup | own customers = payment fee; marketplace **+25%** (cap €75) | Own-CRM floor = our copy of their channel split |
| Ticketcorner.Light | — | own shop ~6%; their channels ~14% | Same story: lower take on own clients |
| fbx today Partner ticket | $39+$49 / mo | **8%** + Stripe ~12% on CHF 25 | Replace with abo floor + packs |
| **fbx proposed** Business/Partner | CHF 390 or 790 / yr | **3%** + Stripe ~7% on CHF 25 (fbx-found); ~Stripe only on CRM clients | Sell CRM / ERP / offline |

Sources: public pricing/help pages cited in the competitor doc (Oct–Dec 2026). Recheck before UI copy freeze.

---

## Example year for a small studio (computed)

Assumptions: CHF market; 40 paid tickets/month at CHF 25 through fbx-found; 20 tickets/month from own CRM; 8 credit-boosts/year via packs or grants; Partner abo.

| Line | CHF / year |
|------|------------|
| Partner abo | 790 |
| Season pack (or grants cover most) | 0–179 |
| Commission on 480 fbx-found tickets × 25 × 3% | 360 |
| Commission on 240 CRM tickets × 25 × 0% | 0 |
| Stripe (organizer-paid, rough Swiss card) on 720 × 25 | organizer cost, not fbx margin |
| **fbx revenue (abo + commission + pack)** | **~1 150–1 329** |

Same studio on Luma Plus at $69/mo ≈ **$828**/yr with **0%** platform fee — fbx earns more but must justify with CRM, ERP, offline sync, and map audience.

---

## Open decisions for Jefferson

1. Lock **credits = 7-day reach** (this doc) vs 3-day / 14-day / map-only.
2. Ship all three packs or only **Starter + Season**.
3. Abo credit grants: **2 / 5** per month, expire or roll?
4. Own-CRM floor: **0%** (recommended) vs 1% vs same 3%.
5. Annual-only at launch vs monthly at +15%.
6. Partner offline sync scope (which entities; conflict rules) — product, not fee math.
7. Non-abo sellers: fbx checkout at **8–10%** (Luma Free–style) or checkout **abo-only**?
8. CHF+EUR+TWINT before CH launch (still open from competitor doc).
9. Replace Core `$39` / `$49` USD prices with these CHF/EUR annual SKUs in Stripe (cutover wave).

---

## Plan impact

Feed numbers into **PR-E2** (credits ledger + commission floor) and billing SKUs; UI packs belong with billing hub, not Map Home. Do not hard-code 8–10% once these SKUs land. See [plans/events-phased-prs.md](../plans/events-phased-prs.md) E2 / E6 and issue [#12](https://github.com/fbxjnotaro/fbx/issues/12).
