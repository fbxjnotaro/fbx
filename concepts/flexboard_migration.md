# Flexboard migration (FBX palette)

Living document for merging the Flexboard admin shell into **functionalbox** (`front/`) while keeping FBX brand colors aligned with [`web/`](../web/) marketing (`#FF5E3A`).

## Source locations

| Item | Path |
|------|------|
| FBX app | [`front/`](../) — package `functionalbox` |
| Flexboard template | [`../Flexboard/FlutterCode/flexboard_flutter_v1/`](../../Flexboard/FlutterCode/flexboard_flutter_v1/) — package `dashboard` |
| Strategy | **FBX-as-base** — keep Firebase, GetX routes, controllers; adopt Flexboard layout patterns and theme tooling |

## Stack diff

| Area | FBX today | Flexboard |
|------|-----------|-----------|
| Router | GetX `GetMaterialApp` | `auto_route` + `get_it` |
| Theme | `app_theme.dart`, `Palette`, `DashboardSurface` | `flex_color_scheme` + `ThemeController` |
| i18n | GetX locales (`en`, `fr`, `de`, `es`) | `easy_localization` (en, ar, es, hi, zh, bn) |
| Charts / calendar | Syncfusion commented out | Syncfusion enabled |

## Brand tokens (`FbxColors` / `fbx_theme.dart`)

| Token | Hex | Usage |
|-------|-----|--------|
| primary | `#FF5E3A` | CTAs, selected nav, `ColorScheme.primary` |
| canvas | `#F5F4F2` | Dashboard / shell background (light) |
| card | `#FFFFFF` | Cards on canvas |
| borderLight | `#E8E6E3` | Card borders |
| formTitle | `#515365` | Headings |
| greyText | `#888DA8` | Secondary text |
| scaffold (legacy) | `#FAFAFA` | Non-dashboard pages |

Flexboard default scheme is overridden by **Functional Box** scheme in [`AppColor`](../../Flexboard/FlutterCode/flexboard_flutter_v1/lib/core/constants/app_color.dart) (`defaultSchemeIndex = 0`).

## Screen inventory (FBX routes)

| Route | Tier | Shell | Action |
|-------|------|-------|--------|
| `/` web auth gate; `/welcome` mobile auth; `/login` native only | External | None | **Web:** Next.js login → Flutter gate → dashboard. **Mobile:** `/welcome` Flexboard auth → shell. Marketing on [`web/`](../web/) |
| `/dashboard` | Common | Consumer | **Keep** — Flexboard-style shell |
| `/workoutfeed`, `/inbox`, `/users`, `/friends`, `/followers`, `/friend-requests` | Common | Consumer | **Keep** |
| `/calendar`, `/add-event`, `/update-event` | Common / Business | Consumer | **Keep** — Flexboard calendar widgets later |
| `/profile*`, `/search` | Common | Consumer / profile template | **Keep** |
| `/business/*` | Business | Business | **Keep** — tables via Flexboard patterns |
| `/transaction-history` | Business | Consumer | **Keep** |

## Shell architecture

```mermaid
flowchart LR
  subgraph consumer [ConsumerShell]
    FbxAppShell[FbxAppShell]
    SideNav[Nav from FbxNavConfig]
    Content[FBX screen widget]
  end
  subgraph business [BusinessShell]
    FbxBusinessShell[FbxBusinessShell]
    BizMenu[Business nav]
    BizContent[Business screen]
  end
  GetXRoutes[GetX routes] --> FbxAppShell
  GetXRoutes --> FbxBusinessShell
  FbxAppShell --> Content
  FbxBusinessShell --> BizContent
```

- [`FbxAppShell`](../lib/shell/fbx_app_shell.dart) replaces layout responsibilities of [`WebInternalTemplate`](../lib/widgets/templates/web_template.dart).
- [`FbxBusinessShell`](../lib/shell/fbx_business_shell.dart) wraps [`BusinessTemplate`](../lib/widgets/templates/business_template.dart) menu + content.

## PR waves (status)

| Wave | Scope | Status |
|------|--------|--------|
| 0 | Inventory + this doc | Done |
| 1 | `fbx_theme.dart`, Flexboard FBX scheme, dark primary fix | Done |
| 2 | `FbxAppShell` / `FbxBusinessShell`, template adapters | Done |
| 3a | Dashboard uses `FbxTheme` / `DashboardSurface` | Done |
| 3a-web | Web `/dashboard` uses real `DashboardScreen` (not `AppHomeScreen` placeholder) | Done |
| 3b-dashboard-visual | Wave 2 Flexboard dashboard widgets (`fbx_flexboard/`, stat cards, header) | Done |
| 3c-shell-polish | Wave 3 shell + Flexboard lang/notification/theme app bar | Done |
| 3d-wave4-shell | Profile/settings visuals, mobile app-bar parity, GetX shell i18n, business shell polish | Done |
| 3e-wave5-calendar | Calendar Flexboard UI, Syncfusion restore, CSV bulk import (Business/Partner) | Done |
| 3f-wave6-dashboard-tiers | Tier-driven dashboard: Common discovery grid; Business/Partner ERP stat row rebalance | Done |
| 3g-wave7-interests-taxonomy | Profile interests Flexboard picker; static taxonomy JSON; `interestIds` on user | Done |
| 3h-wave8-tags-competencies | Event `tagIds` + CSV import; tag-overlap discovery; competency taxonomy picker | Done |
| 3i-profile-routes | Option A URLs: `/profile` view + `/profile/*` edit; legacy `/profileEdit/*` redirects | Done |
| 3j-wave9-subscriptions-core | Core Postgres subscriptions API; Flutter `FbxSubscriptionCorePanel` with `DATA_BACKEND=core` | Done |
| 3b–c | Calendar, business, social via shells (no controller rewrite) | Done (shell-level) |
| 4 | i18n notes, theme toggle cleanup (documentation only; strings in 3d-wave4-shell) | Done |
| 5 | QA matrix below | Documented |

## i18n alignment (Phase 4)

| System | Locales | Next step |
|--------|---------|-----------|
| Flexboard (`easy_localization`) | en, ar, es, hi, zh, bn | Add `de`, `fr`, `it` under `assets/translations/` when migrating off GetX strings |
| FBX GetX shell ([`fbx_translations.dart`](../lib/i18n/fbx_translations.dart)) | en, fr, de, es | Nav, profile sub-nav, business nav, app-bar chrome — profile form fields still English |
| FBX GetX full app | en, fr, de, es | ARB migration ([i18n.md](./i18n.md) Phase 3) |
| Web / Core | en, de, fr, it, es | Source of truth for marketing + API |

Theme: language icon in app bar uses `ColorScheme.primary` (FBX orange). Light/dark toggle uses [FbxTheme](../lib/theme/fbx_theme.dart) via `customLightTheme` / `customDarkTheme`. Mobile uses white accent on the orange app bar.

### Wave 4 (3d-wave4-shell) manual checks

| Area | Check |
|------|--------|
| Shell i18n | Language popup switches sidebar, business nav, profile sub-nav labels (EN/FR/DE/ES) |
| Profile / Settings | Canvas + card layout; orange sub-nav pill; Settings highlights sidebar Settings |
| Business | `FbxBusinessShell` nav pill; requests count badge; canvas on wide web |
| Mobile | Lang/notification/theme in app bar; no lang/notification end drawer |

### Wave 9 (3i-profile-routes) manual checks

| Area | Check |
|------|--------|
| Profile view | Sidebar Profile → `/profile` loads read-only card |
| Edit sub-routes | `/profile/general`, `/profile/interests`, etc. |
| Settings | Footer Settings → `/profile/settings` (not grouped under Profile nav pill) |
| Legacy | `/profileEdit/interests` redirects to `/profile/interests` |

### Wave 8 (3h-wave8-tags-competencies) manual checks

| Area | Check |
|------|--------|
| Competencies | `/profile/competencies` — taxonomy picker; saves `competencyIds` + labels |
| Event tags | Add/update event — tag picker (max 3); public events require ≥1 tag |
| CSV import | `tags` column resolves to taxonomy ids; unknown tags warn; public rows need valid tag |
| Discovery | Common dashboard ranks by `interestIds` ∩ `event.tagIds`; `@level` → `audienceLevel` boost |

### Wave 7 (3g-wave7-interests-taxonomy) manual checks

| Area | Check |
|------|--------|
| Interests UI | `/profile/interests` — search, category chips, orange selected pills, max 12 |
| Save | Firestore `interestIds` + denormalized `interests` labels; legacy free-text migrates on load |
| i18n | Category/interest labels switch with language popup (EN/FR/DE/ES) |
| Discovery | Common dashboard scoring uses `interestIds` labels when taxonomy loaded |

### Wave 6 (3f-wave6-dashboard-tiers) manual checks

| Area | Check |
|------|--------|
| Common | Compact calendar strip; search filters grid; profile CTA when interests/competencies empty; no earnings/social ERP row |
| Business | Full events card; 3 aligned stat boxes; Customers tab; even spacing at wide/narrow widths |
| Partner | Same as Business + Private tab |

### Wave 5 (3e-wave5-calendar) manual checks

| Area | Check |
|------|--------|
| Calendar UI | `/calendar` canvas + card tabs; month/week/day views; FAB creates event |
| Syncfusion | Owned events render on grid; tap opens event detail |
| Invites tab | Invitation cards in card container; empty state translated |
| CSV import | Business/Partner: Import + Download template; preview shows errors; confirm writes events |
| Tier guard | Common user: no import buttons |
| i18n | Calendar strings switch with language popup |

## QA matrix (manual)

| Platform | Check |
|----------|--------|
| Web (Chrome) | Login → dashboard; nav highlights; primary orange `#FF5E3A`; canvas `#F5F4F2` on dashboard |
| Web | Business nav visible for Partner; business customers/requests load |
| Web | Narrow width: drawer opens; wide: sidebar visible |
| macOS / Windows | Same shell; window resize |
| iOS / Android | Mobile template / bottom nav unchanged; theme primary orange |
| Regression | Firebase auth, GetX deep links, Stripe web guard |

## Related

- [fbx_concept.md](./fbx_concept.md)
- [i18n.md](./i18n.md) — Flutter ARB after Flexboard prep
- [core_platform_phase1.md](./core_platform_phase1.md)
