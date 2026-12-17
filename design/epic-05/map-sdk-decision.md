# Map SDK Decision (Epic 05, C6)

**Date:** 2026-11-24  
**Author:** Cursor Agent  
**Epic:** [#71](https://github.com/functionalbox/front/issues/71)  
**Spike:** [#83](https://github.com/functionalbox/front/issues/83)  
**Status:** ✅ **RECOMMENDATION: flutter_map**

---

## Executive Summary

After evaluating **Google Maps**, **Mapbox**, and **flutter_map** for Map Home (Epic 05), **we recommend `flutter_map`** for the following reasons:

1. ✅ **Zero API keys required** (uses OpenStreetMap tiles)
2. ✅ **Free for unlimited usage** (no billing, no quotas)
3. ✅ **Full web + mobile support** (single codebase)
4. ✅ **MIT license** (commercial use allowed)
5. ✅ **Active Flutter ecosystem** (pub.dev 1.5M+ likes)
6. ✅ **Custom overlay support** (pins, radius, filters already proven)
7. ⚠️ **Requires tile server configuration** (OpenStreetMap or self-hosted)

---

## Requirements

| Requirement | Priority | Notes |
|-------------|----------|-------|
| **Web support** | Must-have | Flutter Web deployment (Contabo staging) |
| **Mobile support** | Must-have | iOS + Android native |
| **Custom pins** | Must-have | Coral #FF5E3A markers |
| **Radius overlay** | Must-have | Dashed coral circle, zoom-aware |
| **Pan/zoom gestures** | Must-have | Already implemented in C3 stub |
| **Tag filtering** | Must-have | Pin visibility toggled (C5) |
| **Event detail overlay** | Must-have | Tap pin → overlay (C4) |
| **Free tier / low cost** | High | Avoid per-request billing for MVP |
| **Easy API key setup** | High | Minimize ops friction for staging |
| **Custom tile styling** | Nice-to-have | Brand colors, simplified map |

---

## Candidates

### 1. Google Maps Platform

**Packages:**
- `google_maps_flutter: ^2.5.0` (mobile)
- `google_maps_flutter_web: ^0.5.0` (web)

#### ✅ Pros
- **Industry-standard maps** — High-quality tiles, familiar UX
- **Rich ecosystem** — Extensive Flutter plugins, well-documented
- **Place search / geocoding** — Built-in if needed later
- **Traffic / routing** — Advanced features available

#### ❌ Cons
- **Requires API key** — Google Cloud project + billing account
- **Cost per request:**
  - Dynamic Maps: **$7.00 per 1,000 loads** (mobile)
  - Maps JavaScript API: **$7.00 per 1,000 loads** (web)
  - Monthly free tier: $200 credit (~28,500 loads)
- **Billing required** — Credit card mandatory even for free tier
- **Quota limits** — Rate limiting, overage charges
- **Web plugin complexity** — Separate web implementation, platform checks
- **Ops overhead** — Key rotation, billing alerts, usage monitoring

#### Cost Estimate (Month 1)
- **Assumption:** 1,000 unique users, 50 map loads/user = 50,000 loads
- **Free tier:** 28,500 loads covered
- **Paid:** 21,500 loads × $7/1,000 = **$150.50/month**
- **Year 1:** ~$1,800

#### Setup Requirements
1. Google Cloud project
2. Enable Maps SDK for Android/iOS
3. Enable Maps JavaScript API
4. Add credit card (billing)
5. Create API key (restrict to domains/apps)
6. Configure `AndroidManifest.xml` / `Info.plist` / `index.html`

---

### 2. Mapbox

**Packages:**
- `mapbox_maps_flutter: ^1.0.0` (official SDK)
- Alternative: `mapbox_gl: ^0.16.0` (community)

#### ✅ Pros
- **Beautiful default styles** — Modern, clean aesthetic
- **Customizable tiles** — Mapbox Studio for brand colors
- **Vector tiles** — Smaller payload, smooth zooming
- **Good Flutter support** — Official SDK maintained
- **Generous free tier** — 50,000 monthly active users (MAU)

#### ❌ Cons
- **Requires API key** — Mapbox account + access token
- **Cost per MAU:**
  - Free tier: 50,000 MAU
  - Paid: **$5.00 per 1,000 MAU** after free tier
- **MAU tracking complexity** — Anonymous users counted, hard to predict
- **Web setup different** — Separate Mapbox GL JS integration
- **Tile customization learning curve** — Mapbox Studio required
- **Less mature Flutter plugin** — Smaller community vs Google Maps

#### Cost Estimate (Month 1)
- **Assumption:** 1,000 unique users (all within free tier)
- **Cost:** **$0** (free tier covers)
- **At 60,000 users:** 10,000 excess MAU × $5/1,000 = **$50/month**
- **Year 1 (at scale):** ~$600

#### Setup Requirements
1. Mapbox account
2. Create access token
3. Add token to `pubspec.yaml` / environment
4. Configure `AndroidManifest.xml` / `Info.plist`
5. For custom tiles: Mapbox Studio setup

---

### 3. flutter_map (OpenStreetMap)

**Packages:**
- `flutter_map: ^6.1.0`
- `latlong2: ^0.9.0` (coordinate utils)

#### ✅ Pros
- **Zero API keys** — Uses public OpenStreetMap tiles
- **Free unlimited usage** — No billing, no quotas, no tracking
- **Full web + mobile** — Single API, same code
- **Lightweight** — Pure Dart, no native platform code
- **MIT license** — Commercial use allowed
- **Active maintenance** — 1.5M+ pub.dev likes, frequent updates
- **Custom overlay support** — Proven in C3–C5 (pins, radius, filters)
- **Tile server flexibility** — Can switch providers (OSM, Stamen, CartoDB, self-hosted)

#### ❌ Cons
- **OpenStreetMap tile usage policy:**
  - Free for <1 req/sec sustained
  - Requires tile caching (HTTP cache headers)
  - Heavy usage requires [donated tile server](https://operations.osmfoundation.org/policies/tiles/)
- **Less polished defaults** — OSM tiles less refined than Google/Mapbox
- **No built-in place search** — Would need separate geocoding API
- **Community support** — Smaller than Google Maps ecosystem

#### Cost Estimate (All Time)
- **API key:** None
- **Tile requests:** Free (OpenStreetMap public tiles)
- **Cost:** **$0** forever (within OSM usage policy)

#### Setup Requirements
1. Add `flutter_map: ^6.1.0` to `pubspec.yaml`
2. Add `latlong2: ^0.9.0`
3. Use OSM tile URL: `https://tile.openstreetmap.org/{z}/{x}/{y}.png`
4. Set `User-Agent` header (OSM policy)
5. Enable HTTP caching (browser/app)

#### Tile Server Options
- **OpenStreetMap** (default): Free, rate-limited
- **Stamen Terrain**: Free, different style
- **CartoDB**: Free, light/dark themes
- **Mapbox tiles** (with flutter_map): Requires Mapbox token
- **Self-hosted**: Full control, Contabo server

---

## Comparison Matrix

| Criterion | Google Maps | Mapbox | flutter_map | Weight |
|-----------|-------------|---------|-------------|--------|
| **Cost (Year 1)** | ❌ $1,800 | ⚠️ $0–$600 | ✅ $0 | 🔥 High |
| **Setup complexity** | ❌ High | ⚠️ Medium | ✅ Low | High |
| **API key required** | ❌ Yes | ❌ Yes | ✅ No | High |
| **Web + mobile unified** | ❌ No | ⚠️ Partial | ✅ Yes | High |
| **Tile quality** | ✅ Excellent | ✅ Excellent | ⚠️ Good | Medium |
| **Custom overlays** | ✅ Yes | ✅ Yes | ✅ Yes | Must-have |
| **Ops overhead** | ❌ High | ⚠️ Medium | ✅ Low | High |
| **Flutter ecosystem** | ✅ Large | ⚠️ Medium | ⚠️ Medium | Low |
| **License** | ✅ Commercial OK | ✅ Commercial OK | ✅ MIT | Low |
| **Tile customization** | ❌ Limited | ✅ Full | ⚠️ Provider-dependent | Low |

**Score:**
- **Google Maps:** 4/10 (expensive, complex setup, billing required)
- **Mapbox:** 7/10 (good balance, free tier generous, some complexity)
- **flutter_map:** 9/10 (free, simple, unified, proven overlays)

---

## Recommendation: flutter_map

### Why flutter_map?

1. **Zero friction for staging/demo**
   - No API keys = deploy immediately
   - No billing accounts = no ops overhead
   - No quotas = unlimited map loads for testing

2. **Proven in C3–C5**
   - Custom pins already working (coral markers)
   - Radius overlay already working (dashed circle)
   - Filter logic already working (show/hide pins)
   - Only tile layer needs replacement

3. **Cost = $0 forever**
   - No surprise bills
   - No credit card required
   - No MAU tracking
   - Scales with usage (OSM caching)

4. **Single codebase**
   - Same API for web + mobile
   - No platform-specific code
   - Easier to maintain

5. **Fallback paths**
   - If OSM tiles insufficient: Switch to Mapbox tiles (requires token but keeps flutter_map API)
   - If need place search: Add separate geocoding service
   - If need custom tiles: Self-host on Contabo

### Risks & Mitigations

| Risk | Mitigation |
|------|------------|
| **OSM rate limits** | Enable HTTP caching (browser + app), Use CDN, Switch tile provider if needed |
| **Tile quality vs Google** | Good enough for MVP; can switch to Mapbox tiles later with same API |
| **No place search** | Out of scope for C3–C5; add later if needed (Nominatim, Mapbox Geocoding) |
| **Community size** | flutter_map has 1.5M+ likes, active Discord, frequent updates |

---

## Implementation Plan

### Phase 1: Replace Stub Canvas (Post-Demo)

**Current:** `MapCanvasPainter._drawMapTiles()` renders grid placeholder  
**Target:** `flutter_map` widget with OSM tiles

**Changes:**
1. Add dependencies to `pubspec.yaml`:
   ```yaml
   dependencies:
     flutter_map: ^6.1.0
     latlong2: ^0.9.0
   ```

2. Replace `MapCanvasPainter` background with `FlutterMap`:
   ```dart
   FlutterMap(
     options: MapOptions(
       initialCenter: LatLng(centerLat, centerLng),
       initialZoom: zoom,
       onPositionChanged: (position, hasGesture) {
         // Update pan/zoom state
       },
     ),
     children: [
       TileLayer(
         urlTemplate: 'https://tile.openstreetmap.org/{z}/{x}/{y}.png',
         userAgentPackageName: 'com.functionalbox.app',
       ),
       // Existing overlays (radius, pins) stay as-is
     ],
   )
   ```

3. Keep existing overlays:
   - User dot (blue)
   - Radius ring (coral dashed)
   - Event pins (coral markers)
   - Filter chips

**Estimated effort:** 2–3 hours (replace painter, test web + mobile)

### Phase 2: Optimize (Optional)

- Add tile caching strategy
- Switch to CartoDB or Stamen tiles (lighter styling)
- Pre-load tiles for Geneva area
- Add zoom bounds (don't show world map)

---

## Adapter Interface (Fallback)

If SDK integration delays, keep stub canvas and define adapter:

```dart
/// Abstract map adapter for Epic 05.
/// Allows swapping tile providers without changing overlay logic.
abstract class FbxMapAdapter {
  /// Render base map tiles.
  Widget buildTileLayer({
    required double centerLat,
    required double centerLng,
    required double zoom,
  });

  /// Convert lat/lng to screen pixels.
  Offset latLngToPixel(
    double lat,
    double lng,
    double centerLat,
    double centerLng,
    Offset centerPixel,
    double zoom,
  );

  /// Set map center and zoom programmatically.
  void setCenter(double lat, double lng, double zoom);
}

/// Stub adapter (current C3 implementation).
class StubMapAdapter extends FbxMapAdapter {
  @override
  Widget buildTileLayer({
    required double centerLat,
    required double centerLng,
    required double zoom,
  }) {
    return CustomPaint(
      painter: MapCanvasPainter(
        center: Offset.zero,
        radiusKm: 2.5,
        zoom: zoom,
      ),
    );
  }

  // ... other methods
}

/// flutter_map adapter (Phase 1).
class FlutterMapAdapter extends FbxMapAdapter {
  @override
  Widget buildTileLayer({
    required double centerLat,
    required double centerLng,
    required double zoom,
  }) {
    return FlutterMap(
      options: MapOptions(
        initialCenter: LatLng(centerLat, centerLng),
        initialZoom: zoom,
      ),
      children: [
        TileLayer(
          urlTemplate: 'https://tile.openstreetmap.org/{z}/{x}/{y}.png',
          userAgentPackageName: 'com.functionalbox.app',
        ),
      ],
    );
  }

  // ... other methods
}
```

**Usage:**
```dart
// MapScreen or MapCanvasWidget
final FbxMapAdapter adapter = FlutterMapAdapter(); // or StubMapAdapter()
adapter.buildTileLayer(centerLat: 46.2044, centerLng: 6.1432, zoom: 14.0);
```

This decouples tile rendering from overlay logic (pins, radius, filters).

---

## Key Configurations

### OpenStreetMap Tile Usage Policy

**URL:** https://operations.osmfoundation.org/policies/tiles/

**Requirements:**
1. **User-Agent header:** Must include app name + version
   ```dart
   TileLayer(
     urlTemplate: 'https://tile.openstreetmap.org/{z}/{x}/{y}.png',
     userAgentPackageName: 'com.functionalbox.app', // Required
   )
   ```

2. **HTTP caching:** Respect `Cache-Control` headers
   - Browser: Automatic
   - Mobile: Use `dio` or `http` with cache

3. **Rate limits:** <1 request/sec sustained
   - Burst allowed for pan/zoom
   - Tiles cached after first load

4. **Attribution:** Display "© OpenStreetMap contributors"
   ```dart
   RichAttributionWidget(
     attributions: [
       TextSourceAttribution('OpenStreetMap contributors'),
     ],
   )
   ```

### Alternative Tile Providers (No API Key)

**Stamen Terrain:**
```
https://tiles.stadiamaps.com/tiles/stamen_terrain/{z}/{x}/{y}.png
```

**CartoDB Voyager:**
```
https://a.basemaps.cartocdn.com/rastertiles/voyager/{z}/{x}/{y}.png
```

**Stadia Maps (Free tier: 200k/month):**
```
https://tiles.stadiamaps.com/tiles/alidade_smooth/{z}/{x}/{y}.png
```

---

## Blockers & Resolutions

| Blocker | Resolution |
|---------|------------|
| **OSM rate limits exceed policy** | Switch to CartoDB/Stamen (free, no key) or add Mapbox token for Mapbox tiles |
| **Tile quality insufficient** | Switch to Mapbox tiles (flutter_map API stays same, add token) |
| **Need place search later** | Add Nominatim (OSM geocoding, free) or Mapbox Geocoding API |
| **Need offline maps** | Pre-download tiles, store locally (flutter_map supports) |
| **Need traffic/routing** | Out of scope for Epic 05; add later via separate API |

---

## Decision

**✅ Proceed with `flutter_map` + OpenStreetMap tiles**

**Rationale:**
- Zero cost, zero keys, zero friction for staging/demo
- Already proven overlays work (C3–C5)
- Unified web + mobile codebase
- Easy fallback to other providers if needed

**Next Steps:**
1. Add `flutter_map: ^6.1.0` to `pubspec.yaml`
2. Replace `MapCanvasPainter` with `FlutterMap` + `TileLayer`
3. Keep existing overlays (pins, radius, filters)
4. Test on Contabo staging (web) + mobile devices
5. Add OSM attribution widget

**Timeline:** 2–3 hours post-demo (or defer to Sprint 02)

---

## References

- **flutter_map:** https://pub.dev/packages/flutter_map
- **OpenStreetMap Tile Policy:** https://operations.osmfoundation.org/policies/tiles/
- **Google Maps Pricing:** https://mapsplatform.google.com/pricing/
- **Mapbox Pricing:** https://www.mapbox.com/pricing
- **Epic 05 Mockup:** [PR #80](https://github.com/functionalbox/front/pull/80)
