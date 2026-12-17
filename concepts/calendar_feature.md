# Calendar: Bulk Event Import

Specification for registering **many events from one file** (CSV v1), with strict format rules, in-app validation, preview/confirm, then batch create. After import, users edit individual events via existing CRUD ([`AddEventScreen`](../lib/views/internal/add_event_screen.dart)).

Parent product context: [fbx_concept.md](./fbx_concept.md).

---

## Problem and goals

| Goal | Detail |
|------|--------|
| Bulk create | Business (primary) uploads one file → many events |
| Strict format | Reject invalid files early; documented template |
| Safe commit | No Firestore writes until user confirms preview |
| Single-event CRUD | Reuse current calendar and add/edit screens after import |
| Calendar centrality | Entry point from calendar UI, not buried in settings |

**Non-goals for v1:** ODT support, auto-expanding recurring series into many rows, server-side geocoding, importing invitees as full user graphs.

**Geocoding (client, v1):** On import commit, each row’s `location` string is forward-geocoded (Nominatim) and stored as `latitude` / `longitude` on the Firestore event doc. CSV columns for lat/lng are **not** required in v1.

---

## User flow

```mermaid
sequenceDiagram
  participant User
  participant CalendarUI
  participant Parser
  participant PreviewUI
  participant Firestore

  User->>CalendarUI: Import events
  User->>CalendarUI: Pick CSV file
  CalendarUI->>Parser: Parse and validate
  Parser-->>PreviewUI: ImportParseResult
  PreviewUI->>User: Table errors warnings
  alt HasBlockingErrors
    User->>PreviewUI: Fix file re-upload
  else NoBlockingErrors
    User->>PreviewUI: Confirm import
    PreviewUI->>Firestore: addEvent per valid row
    Firestore-->>CalendarUI: Refresh CalendarGController
    User->>CalendarUI: Edit one event if needed
  end
```

### Steps (UI)

1. **Entry** — Calendar toolbar: “Import events” + “Download template”.
2. **Pick file** — `file_picker` ([`pubspec.yaml`](../pubspec.yaml)); accept `.csv` (and optionally `.txt` with same content).
3. **Parse & validate** — Loader; no database writes.
4. **Preview** — Full-screen or large dialog (important on Business desktop):
   - Summary: `N valid`, `W warnings`, `E errors`
   - Table: `external_id`, `name`, `from` → `to`, `price`, status
   - Expand row: parsed description + messages
   - **Confirm** disabled if `E > 0`; optional checkbox if warnings only
5. **Import** — Progress `i / N`; partial failure list by `external_id`
6. **Done** — Toast + refresh [`CalendarGController`](../lib/controllers/calendar_controller.dart); open any event in `AddEventScreen` for edit

---

## File formats

### v1 canonical: CSV (UTF-8)

| Format | v1 | Notes |
|--------|----|--------|
| **CSV** | Yes | Primary; comma-separated, RFC 4180 quoting |
| **XLSX** | Optional later | Same columns, sheet name `events`, row 1 = headers |
| **ODT** | No | Ask users to export CSV from LibreOffice/Excel |

### File layout

**Line 1 — magic header (required)**

```csv
#FBX_EVENTS,v=1,timezone=Europe/Lisbon
```

| Token | Required | Meaning |
|-------|----------|---------|
| `#FBX_EVENTS` | Yes | Magic; reject file if missing |
| `v=1` | Yes | Schema version |
| `timezone` | Yes | IANA zone for naive datetimes in file (e.g. `Europe/Lisbon`, `America/New_York`) |

Optional: `owner=<business_id>` for audit (not required v1).

**Line 2 — column headers (fixed names, this order)**

```csv
external_id,name,description,location,from_datetime,to_datetime,is_all_day,price,member_limit,is_public,color_hex,recurrence_rule,tags,invite_emails
```

**Line 3+ — one event per row**

| Rule | Value |
|------|--------|
| Encoding | UTF-8 |
| Empty rows | Not allowed in data section |
| Max rows | Business/Partner: **200**; Common (if allowed): **5** — TBD |
| Line endings | LF or CRLF |

---

## Column specification

Maps to [`EventModel`](../lib/modals/event_model.dart) and [`addEvent()`](../lib/utils/event_utils.dart).

| Column | Required | Type | Validation |
|--------|----------|------|------------|
| `external_id` | Yes | string | `^[A-Za-z0-9_-]{1,64}$`, unique within file |
| `name` | Yes | string | 3–120 chars |
| `description` | Yes | string | [FBX description blocks](#fbx-description-block-format) |
| `location` | Yes | string | 3–200 chars |
| `from_datetime` | Yes* | datetime | `YYYY-MM-DDTHH:mm` or `YYYY-MM-DD` if all-day |
| `to_datetime` | Yes* | datetime | After `from_datetime` |
| `is_all_day` | Yes | bool | `true` / `false` (case-insensitive) |
| `price` | Yes | number | `0` or decimal ≥ 0; Business may require rules for paid |
| `member_limit` | Yes | int | ≥ 0 → stored as `memberLimt` |
| `is_public` | Yes | bool | `true` / `false` |
| `color_hex` | No | string | `#RRGGBB` or empty → app default |
| `recurrence_rule` | No | string | Empty or RRULE fragment compatible with app (see below) |
| `tags` | No | string | Semicolon-separated, e.g. `yoga;beginner` |
| `invite_emails` | No | string | Semicolon-separated emails; resolve after confirm |

\*For **new** imports, align with [`_createEventFunction`](../lib/views/internal/add_event_screen.dart): `from`/`to` in the future (Business may allow past-dated archive—product decision).

### Datetime rules

- Naive values in CSV are interpreted in **file header timezone**.
- All-day: `is_all_day=true`, use `YYYY-MM-DD` for from/to dates; app sets day boundaries.
- Stored in Firestore as `Timestamp` on `from` / `to` (UTC internally).

### Recurrence (`recurrence_rule`)

Empty = non-repeating.

If set, use same style as manual create (iCalendar-like fragments), e.g.:

```text
FREQ=WEEKLY;BYDAY=MO,WE;INTERVAL=1
FREQ=DAILY;INTERVAL=1
FREQ=MONTHLY;BYMONTHDAY=15;INTERVAL=1
```

Built in app via `getRecurrenceRuleByValues()` in [`add_event_screen.dart`](../lib/views/internal/add_event_screen.dart). Importer should accept the same strings or reject with a clear line error.

**v1:** One CSV row = one stored event (no auto-expansion of recurrence into multiple rows).

### Color (`color_hex`)

Parse to `Color` for `EventModel.color` (`color!.value` in `toJson()`). Default if empty: theme primary or black as in manual create.

### Tags

Not a field on `EventModel` today—options:

- Store in description footer, or
- Add `tags: string[]` on event doc later

Document v1: **persist in Firestore as optional `tags` array** when implementing; parser may accept column and mapper adds field to JSON if backend agrees.

### Invite emails

- Resolve to user IDs after confirm via existing user lookup.
- Unknown emails → **warning**, create event without that invite.
- Pass resolved users to `addEvent(..., peopleList: ...)`.

---

## FBX description block format

Single CSV cell; multiline allowed inside quotes.

### Syntax

- Block starts with a header line: `@block_name` (lowercase, underscore allowed).
- Content follows until the next `@` header or end of cell.

### Required blocks

| Block | Purpose | Max length (suggested) |
|-------|---------|----------------------|
| `@summary` | List cards, search snippet | 200 chars |
| `@details` | Full body; markdown-lite OK | 4000 chars |

### Optional blocks

| Block | Purpose |
|-------|---------|
| `@requirements` | Bullet list (lines starting with `- `) |
| `@level` | `beginner`, `intermediate`, or `advanced` |
| `@contact` | Event-specific contact |

### Example (inside one CSV cell)

```text
@summary
Morning vinyasa for all levels.

@details
45 minutes in Studio A. Bring your own mat.

@requirements
- Mat
- Towel

@level
beginner

@contact
coach@example.com
```

### Validation policy (v1)

| Issue | Severity |
|-------|----------|
| Missing `@summary` or `@details` | **Error** |
| Malformed header (not `@name`) | **Error** |
| Unknown `@block` | **Warning** (import allowed) |
| Over max length | **Error** |

Parser output: normalized string for `EventModel.description` (canonical re-serialization) plus optional parsed fields for preview UI.

---

## Parser and validation architecture

Planned modules under `lib/` (names illustrative):

| Module | Responsibility |
|--------|----------------|
| `event_import_schema.dart` | Version, columns, regexes, limits |
| `event_import_parser.dart` | Bytes → `List<RawEventRow>` |
| `event_import_validator.dart` | File + row rules → `ImportParseResult` |
| `event_import_mapper.dart` | Valid row → `EventModel` + defaults (`ownerId`, `createdAt`) |
| `event_import_service.dart` | Orchestrate confirm → `addEvent()` loop |

### Result types (conceptual)

```dart
class ImportIssue {
  int lineNumber;
  String code;       // e.g. MISSING_SUMMARY, DUPLICATE_EXTERNAL_ID
  String message;
  bool blocking;
}

class ImportRowResult {
  int lineNumber;
  String? externalId;
  EventModel? event;
  List<ImportIssue> errors;
  List<ImportIssue> warnings;
}

class ImportParseResult {
  String? fileTimezone;
  int schemaVersion;
  List<ImportRowResult> rows;
  int get validCount => ...;
  int get errorCount => ...;
  bool get canConfirm => errorCount == 0;
}
```

### File-level checks

- Magic line and `v=1`
- Timezone valid IANA
- Header row exact match (column names and order)
- Row count ≤ cap for user tier

### Row-level checks

- All required columns present
- Types and ranges
- `to_datetime` > `from_datetime`
- Duplicate `external_id` in file
- Optional: duplicate `(name, from_datetime)` → warning

---

## Preview UI (planned)

| Element | Behavior |
|---------|----------|
| Route | e.g. `EventImportPreviewScreen` |
| Access | [`CalendarEventScreen`](../lib/views/internal/calendar_event_screen.dart) — Import button |
| Summary bar | Valid / warning / error counts |
| Data table | Sortable by line, filter “errors only” |
| Row expand | Rendered description + issue list |
| Confirm | Calls `EventImportService.commit()` |
| Cancel | Discard parsed result, no writes |

Desktop/tablet: wide table; mobile: card list per row.

---

## Persistence and batching

### v1 client path

For each confirmed row:

1. Build `EventModel` (same shape as manual create).
2. Call [`addEvent(eventModel, peopleList)`](../lib/utils/event_utils.dart).
3. Update user `myEvents` array (already inside `addEvent`).

### Limits

| Concern | Approach |
|---------|----------|
| Many sequential awaits | Show progress; consider isolating failures per row |
| Firestore batch | Optional `writeBatch` if refactored; current API is one doc per `addEvent` |
| Idempotency | Store `importBatchId` + `externalId` on event; skip duplicate re-import — recommended |

### Server path (recommended before large production use)

Cloud Function `importEvents`:

- Re-validate auth and `UserStatus`
- Re-run validation rules
- Batch writes (≤ 500 ops per batch)
- Return per-row success/failure

---

## Permissions

| Tier | Bulk import |
|------|-------------|
| **Business** | Yes, up to 200 rows |
| **Partner** | Yes, same or higher cap |
| **Common** | TBD: disallow v1 OR cap at 5 rows |

Enforce in UI and on backend.

---

## Template asset

Ship downloadable template with example row:

- Path (TBD at implement): `assets/templates/fbx_events_template_v1.csv`
- Or copy from `concepts/templates/fbx_events_template_v1.csv` when added

“Download template” copies asset or triggers browser download on web.

---

## Example file

```csv
#FBX_EVENTS,v=1,timezone=Europe/Lisbon
external_id,name,description,location,from_datetime,to_datetime,is_all_day,price,member_limit,is_public,color_hex,recurrence_rule,tags,invite_emails
EVT-001,Morning Yoga,"@summary
Wake-up flow for all levels.
@details
45 minutes in the main room.
@level
beginner",Studio A - Rua Example 10,2026-06-01T09:00,2026-06-01T10:00,false,15.00,20,true,#FF6B00,,yoga;morning,
EVT-002,Open Gym,"@summary
Open box hours.
@details
Self-guided training. Coach on floor.
@requirements
- Wrist wraps optional",Main Floor,2026-06-02,2026-06-02,true,0,50,true,,,crossfit;open,
```

---

## Implementation checklist

Use when returning to build (no code in this doc pass).

- [ ] Add `concepts/templates/fbx_events_template_v1.csv` or `assets/templates/...`
- [ ] `event_import_schema.dart` — constants and regexes
- [ ] `event_import_parser.dart` — CSV parsing (package: `csv` or manual RFC 4180)
- [ ] `event_import_validator.dart` + description block parser
- [ ] `event_import_mapper.dart` → `EventModel`
- [ ] `event_import_service.dart` — commit loop + progress stream
- [ ] `event_import_preview_screen.dart` — UI
- [ ] Calendar entry: Import + Download template
- [ ] Unit tests: golden CSV fixtures (valid, missing summary, bad dates, duplicate id)
- [ ] Tier guard + row cap
- [ ] Optional: Firestore `tags`, `externalId`, `importBatchId` fields
- [ ] Optional: Cloud Function for server validation
- [ ] Docs: link from Business onboarding (“Prepare your schedule CSV”)

---

## Related code

| File | Role |
|------|------|
| [`lib/modals/event_model.dart`](../lib/modals/event_model.dart) | Event fields |
| [`lib/utils/event_utils.dart`](../lib/utils/event_utils.dart) | `addEvent`, `updateEvent`, `deleteEvent` |
| [`lib/views/internal/add_event_screen.dart`](../lib/views/internal/add_event_screen.dart) | Manual create/edit, recurrence builder |
| [`lib/views/internal/calendar_event_screen.dart`](../lib/views/internal/calendar_event_screen.dart) | Calendar home — import entry |
| [`lib/controllers/calendar_controller.dart`](../lib/controllers/calendar_controller.dart) | Refresh after import |

---

## Open decisions

1. Common tier: allow bulk import or Business-only?
2. Unknown `@blocks`: warning vs error (v1 recommendation: **warning**).
3. Persist `tags` on event document vs embed in description only.
4. Past-dated rows allowed for Business?
5. Client-only import vs Cloud Function before launch.
