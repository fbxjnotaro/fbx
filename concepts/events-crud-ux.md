# fbx - Events CRUD UI/UX (map + organizer)

Experience target for Next.js (`apps/web`). Flutter is out. Map discovery context: [fbx_mapa.md](./fbx_mapa.md) and Map Home architecture notes in the Project store.

Principles applied while shaping this: **Experience First** (tight organizer loop, honest money UI), **Model the Domain** (event states and fee modes as explicit types, not boolean soup).

## Jobs

| Actor | Job |
|-------|-----|
| Guest / member | Find nearby sport/wellness events on the map; open detail; RSVP or pay |
| Organizer | Create, edit, bulk-create events; see credits and abo benefits; optionally boost |
| System | Imported free events appear like user events with attribution |

## Information architecture

```text
/explore                     Map Home (discovery)
/events/new                  Create (single)
/events/[id]/edit            Edit
/events/import               Bulk CSV/JSON
/events                      Organizer list (table + map mini)
/settings/billing            Credits, abo, invoices (existing hub)
```

Deep links from map pin → detail sheet → **Edit** only if `owner_id == me`.

## Map Home (consumer)

Keep one composition: map plane + filter chips + list/sheet. No dashboard clutter in the first viewport of `/explore`.

- Pins encode **kind** and **free vs paid** without badge stickers on the hero chrome.
- Detail sheet: title (locale), time, venue, perks (`free_food`…), price, host, **source attribution** if imported, primary CTA (Join / Buy / Get directions).
- Filters: kind, free entry/food/drink, radius, text. Ranking uses relevance first; boosted paid listings get a quiet “Promoted” line in the sheet, not a floating badge on the map.

## Organizer create / edit (single)

One scroll form, sections in order:

1. **What.** Title, description (source locale), kind, tags.
2. **When / where.** Datetime, timezone, map pin picker (lat/lng required to publish public).
3. **Capacity & price.** Member limit. Price `0` locks listing to free path.
4. **Perks.** Free entry/food/drink toggles (entry auto-on if price 0).
5. **Money.** Only if price > 0.
   - Credits cost to publish (or “included in abo”).
   - Checkout path: fbx payments (shows **min commission**) vs external/door (credits only).
   - Optional **boost** slider (commission above floor) with live rank hint.
6. **Publish.** Draft vs publish. Block publish if paid + no credits/abo entitlement + Connect not ready when using fbx payments.

Edit reuses the same form. Changing price from 0 → paid runs the money gate again.

## Bulk

Reuse [calendar_feature.md](./calendar_feature.md) flow in Next:

1. Download template.
2. Upload CSV/JSON.
3. Preview table with row errors.
4. Confirm → `POST /v1/events/bulk`.
5. Summary: created / skipped / credit spend.

Same field set as single create. No second schema.

## Free vs paid, credits, abo, booster (UI copy rules)

| State | UI |
|-------|-----|
| Free | “Free to list”. No credit burn. |
| Paid + no abo | “Uses N listing credits”. Show balance + buy pack link. |
| Paid + VIP/Business abo | “Listing included” or discounted credits; “Checkout via fbx: minimum 3% per sale”. |
| Booster on | Slider + “Higher share → higher placement among relevant results”. Never promise #1 pin. |
| Imported | Read-only for non-owners; “Source: …” link. |

## Empty / error / trust

- Zero credits: soft block with pack CTA, keep draft saved.
- Connect incomplete: allow draft; publish paid via fbx blocked with link to payout setup.
- Translation: show source locale; “Other languages: auto” with edit-per-locale later (phase 2 UX).

## Motion (2-3 intentional)

1. Pin → sheet expand.
2. Publish success: list row insert + optional map fly-to.
3. Boost slider: rank hint number updates without layout jump.

## Explicit non-goals (v1 UI)

- Full ERP screens (customers live under business routes already).
- Ads manager separate from commission booster.
- Scraper controls in the product UI.
