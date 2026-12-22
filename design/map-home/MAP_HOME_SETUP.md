# Map Home - Setup and Configuration Guide

**Epic 05 - Geolocation & Events Discovery**  
**Last Updated:** November 25, 2026  
**Status:** ✅ Complete

---

## Overview

Map Home is an interactive map-based event discovery feature built with Flutter. It displays events on a map using the user's location (or a manual fallback), allows radius adjustment, tag filtering, and dynamic updates during map navigation.

---

## Architecture

### Technology Stack
- **Map SDK:** `flutter_map: ^6.1.0` with OpenStreetMap tiles
- **Location:** `geolocator: ^10.1.0` for real geolocation
- **State Management:** GetX (`MapFilterController`)
- **HTTP Client:** `http: ^1.1.0` for events API
- **Persistence:** `shared_preferences: ^2.2.2` for radius preferences

### Key Components

| Component | Path | Description |
|-----------|------|-------------|
| **MapScreen** | `lib/views/internal/map_screen.dart` | Main map view with location, events, filters |
| **EventsApiService** | `lib/services/events_api_service.dart` | API client with mock/real mode |
| **LocationService** | `lib/services/location_service.dart` | Geolocation permission and position |
| **MapPreferencesService** | `lib/services/map_preferences_service.dart` | Radius persistence |
| **MapCanvasWidget** | `lib/widgets/map/map_canvas_widget.dart` | flutter_map integration |
| **CurrentLocationButton** | `lib/widgets/map/current_location_button.dart` | Recenter FAB |
| **RadiusSlider** | `lib/widgets/map/radius_slider.dart` | Radius adjustment UI |
| **FbxEventDetailOverlay** | `lib/widgets/discovery/event_detail_overlay.dart` | Event details modal |
| **MapFixtureData** | `lib/models/map_event_fixture.dart` | Mock event data |

---

## Configuration

### Environment Variables

Map Home behavior is controlled via build-time environment variables configured in `defines.*.json` files:

#### **1. API Mode**

Controls whether to use real backend API or simulated data.

```json
{
  "USE_REAL_EVENTS_API": "true"
}
```

| Value | Behavior |
|-------|----------|
| `"true"` | Uses real backend API endpoint (`/v1/events/search`) |
| `"false"` | Uses mock data from `MapFixtureData` with simulated delay |

**Files:**
- **`defines.contabo-staging.json`**: `"true"` (staging environment)
- **`defines.hidora-test.json`**: `"true"` (test environment)
- **`defines.local.json.example`**: `"false"` (development)

#### **2. API Base URL**

Backend API endpoint base URL.

```json
{
  "CORE_API_URL": "https://api-staging.functionalbox.com"
}
```

**Files:**
- **`defines.contabo-staging.json`**: Staging API URL
- **`defines.hidora-test.json`**: Test API URL
- **`defines.local.json`**: `http://localhost:8000` (local backend)

---

## Switching Between Mock and Real Data

### Development (Mock Data)

**When to use:** Local development without backend dependency.

**Setup:**
```bash
# 1. Copy example config
cp defines.local.json.example defines.local.json

# 2. Ensure mock mode is enabled
# defines.local.json:
{
  "USE_REAL_EVENTS_API": "false",
  "CORE_API_URL": "http://localhost:8000"
}

# 3. Run with local config
flutter run -d chrome --dart-define-from-file=defines.local.json
```

**Behavior:**
- Uses 8 fixture events from `MapFixtureData.events`
- 800ms simulated network delay
- Filters by radius using Haversine formula
- No actual HTTP calls

---

### Staging (Real API)

**When to use:** Integration testing with deployed backend.

**Setup:**
```bash
# Run with staging config
flutter run -d chrome --dart-define-from-file=defines.contabo-staging.json
```

**Behavior:**
- Calls `GET https://api-staging.functionalbox.com/v1/events/search`
- Real network requests
- Retry logic with exponential backoff (1s, 2s, 4s)
- 10-second timeout per attempt

**API Contract:**

```
GET /v1/events/search
```

**Query Parameters:**
| Parameter | Type | Required | Description |
|-----------|------|----------|-------------|
| `lat` | float | ✅ | Latitude (decimal degrees) |
| `lng` | float | ✅ | Longitude (decimal degrees) |
| `radius` | float | ✅ | Search radius in km (1-10) |
| `tags` | string | ❌ | Comma-separated tags (e.g., `music,outdoor`) |
| `limit` | int | ❌ | Max results (default 100, max 100) |
| `offset` | int | ❌ | Pagination offset (default 0) |

**Example Request:**
```
GET /v1/events/search?lat=46.2044&lng=6.1432&radius=2.5&tags=music,outdoor
```

**Example Response (200 OK):**
```json
{
  "events": [
    {
      "id": "evt_abc123",
      "title": "Jazz Night at Riverside",
      "description": "Live jazz performance...",
      "latitude": 46.2044,
      "longitude": 6.1432,
      "startTime": "2026-11-26T19:00:00Z",
      "endTime": "2026-11-26T23:00:00Z",
      "tags": ["music", "outdoor", "nightlife"],
      "venue": "Riverside Park",
      "host": {
        "id": "usr_xyz",
        "name": "Geneva Jazz Club",
        "avatarUrl": "https://example.com/avatar.png"
      },
      "attendeesCount": 42,
      "maxCapacity": 100
    }
  ],
  "total": 127,
  "hasMore": true
}
```

**Error Responses:**
- **400 Bad Request**: Invalid parameters (no retry)
- **404 Not Found**: No events found (returns empty list)
- **500 Server Error**: Server failure (retry up to 3 times)
- **Timeout**: Network timeout (retry up to 3 times)

---

## Features

### 1. Location Permission

**Flow:**
1. App opens Map Home → requests location permission
2. **If granted:** Gets current position, centers map
3. **If denied:** Fallback to Geneva (46.2044, 6.1432) + banner warning

**Files:**
- Service: `lib/services/location_service.dart`
- UI: `lib/views/internal/map_screen.dart` (`_requestLocationPermission()`)

**Permissions:**
- **Android:** `ACCESS_FINE_LOCATION`, `ACCESS_COARSE_LOCATION` in `AndroidManifest.xml`
- **iOS:** `NSLocationWhenInUseUsageDescription` in `Info.plist`
- **Web:** Browser prompt

---

### 2. Current Location Button

**Behavior:**
- FAB button (bottom-right corner)
- **Enabled:** Location available → Coral color
- **Disabled:** Permission denied → Grey color
- **Tap:** Recenters map on user location with smooth animation

**Files:**
- Widget: `lib/widgets/map/current_location_button.dart`
- Integration: `lib/views/internal/map_screen.dart` (`_recenterToCurrentLocation()`)

---

### 3. Radius Adjustment

**Behavior:**
- Slider (bottom-left corner)
- **Range:** 1.0 - 10.0 km
- **Steps:** 0.5 km (18 divisions)
- **Persistence:** Saved to `SharedPreferences`, restored on app reopen
- **Default:** 2.5 km (first time)

**Files:**
- Widget: `lib/widgets/map/radius_slider.dart`
- Service: `lib/services/map_preferences_service.dart`
- Key: `'map_discovery_radius'`

**How it works:**
1. User drags slider → `_updateRadius()` called
2. Visual circle updates immediately
3. Value saved to SharedPreferences
4. Events API called with new radius

---

### 4. Tag Filtering

**Behavior:**
- Chips displayed at top of map
- **Tags:** `music`, `nightlife`, `outdoor`, `sports`, `culture`
- **Toggle:** Tap chip to include/exclude tag
- **Filter:** Events API called with `tags` parameter (comma-separated)

**Files:**
- Controller: `lib/controllers/map_filter_controller.dart`
- UI: `lib/views/internal/map_screen.dart`

---

### 5. Dynamic Pan/Zoom Updates

**Behavior:**
- **Debounce:** 500ms after user stops moving map
- **Smart skip:** If moved <100m and radius unchanged → skip reload
- **Cancellation:** New pan cancels previous pending request
- **Loading:** Discrete indicator (top-right), pins stay visible

**Files:**
- Logic: `lib/views/internal/map_screen.dart` (`_onMapMoved()`, `_setupMapEventListener()`)
- Distance calc: Haversine formula (`_calculateDistance()`)

**Performance:**
- Pan <100m: **0 API calls** (smart skip)
- Pan >100m: **1 API call** (after 500ms debounce)
- Rapid pan (5s): **1 API call** (debounced)

---

### 6. Empty/Error States

#### Empty State
**Trigger:** `_events.isEmpty && _eventsError == null`

**UI:**
```
🧭 Nenhum evento por aqui
   Tente aumentar o raio de busca ou
   ajustar os filtros
```

#### Error State
**Trigger:** `_eventsError != null`

**UI:**
```
⚠️  Erro ao carregar eventos
   [error message]
   
   [ 🔄 Tentar novamente ]
```

**Button:** Calls `_loadEvents()` to retry

---

## Testing

### Local Testing (Mock Data)

```bash
# 1. Run with local config
flutter run -d chrome --dart-define-from-file=defines.local.json

# 2. Navigate to Map Home (first tab)

# 3. Verify:
# ✅ Map renders with OSM tiles
# ✅ 8 fixture events appear as coral pins
# ✅ Location button disabled (mock mode uses Geneva)
# ✅ Radius slider shows 2.5 km
# ✅ Tag filters work
# ✅ Tap pin → event detail overlay
# ✅ Pan/zoom → 500ms debounce, reload with filtered events
```

---

### Staging Testing (Real API)

**Prerequisites:**
- Backend endpoint `/v1/events/search` deployed and responding
- Network access to `https://api-staging.functionalbox.com`

```bash
# 1. Run with staging config
flutter run -d chrome --dart-define-from-file=defines.contabo-staging.json

# 2. Navigate to Map Home

# 3. Test Location Permission
# ✅ Browser prompts for location
# ✅ Grant → map centers on real position
# ✅ Deny → fallback to Geneva + orange banner

# 4. Test Radius Adjustment
# ✅ Drag slider to 5.0 km
# ✅ Circle resizes
# ✅ Events reload (check network tab)
# ✅ Close and reopen app → radius restored

# 5. Test Tag Filtering
# ✅ Tap "music" chip → only music events shown
# ✅ Network request includes ?tags=music

# 6. Test Pan/Zoom
# ✅ Pan slowly (<100m) → no reload
# ✅ Pan far (>100m) → reload after 500ms
# ✅ Rapid pan → only 1 reload (debounced)
# ✅ Loading indicator appears (top-right)

# 7. Test Error Handling
# ✅ Disconnect network → "Sem conexão" error
# ✅ Tap "Tentar novamente" → retries load
# ✅ Empty result → "Nenhum evento por aqui"
```

---

### Unit Tests

```bash
# Run all Map Home tests
flutter test test/services/location_service_test.dart
flutter test test/services/map_preferences_service_test.dart
flutter test test/services/events_api_service_test.dart
flutter test test/widgets/map/current_location_button_test.dart
flutter test test/widgets/map/radius_slider_test.dart
flutter test test/views/map_screen_pan_zoom_test.dart

# Run with coverage
flutter test --coverage
genhtml coverage/lcov.info -o coverage/html
open coverage/html/index.html
```

**Test Coverage:**
- **LocationService:** 7 tests (permission flow, timeout, fallback)
- **MapPreferencesService:** 7 tests (save, load, clamp, default)
- **EventsApiService:** 14 tests (mock + real API modes, retry logic)
- **CurrentLocationButton:** 6 tests (render, tap, colors, states)
- **RadiusSlider:** 6 tests (render, drag, labels, divisions)
- **MapScreen:** 5 tests (debounce, pan/zoom, cleanup)

**Total:** 45 tests

---

## Troubleshooting

### "Compilation failed: sin() not defined"

**Problem:** Math functions missing import.

**Fix:**
```dart
import 'dart:math' show pi, sin, cos, sqrt, atan2;
```

Add to:
- `lib/views/internal/map_screen.dart`
- `lib/services/events_api_service.dart`

---

### "API returns 404 / no events"

**Problem:** Backend not deployed or no events in database.

**Fix:**
1. Verify backend endpoint: `curl https://api-staging.functionalbox.com/v1/events/search?lat=46.2044&lng=6.1432&radius=2.5`
2. Check backend logs for errors
3. Seed database with test events

**Workaround:** Use mock mode (`USE_REAL_EVENTS_API: "false"`)

---

### "Location permission denied / button disabled"

**Problem:** User denied location permission or browser blocked.

**Expected:** Fallback to Geneva + orange banner.

**Manual location:** Future feature (C8 fallback not yet implemented).

---

### "Map tiles not loading"

**Problem:** OpenStreetMap rate limit or network issue.

**Symptoms:**
- Grey map, no tiles
- Console: 429 Too Many Requests

**Fix:**
1. Check OSM usage policy: https://operations.osmfoundation.org/policies/tiles/
2. Enable HTTP caching
3. Switch tile provider:
   ```dart
   // In MapCanvasWidget
   urlTemplate: 'https://a.basemaps.cartocdn.com/rastertiles/voyager/{z}/{x}/{y}.png',
   ```

---

### "Events not updating after pan"

**Problem:** Debounce or smart skip preventing reload.

**Check:**
1. Wait 500ms after stopping pan
2. Verify moved >100m (smart skip threshold)
3. Check console for `_onMapMoved` logs
4. Network tab: should see API request after 500ms

---

## Performance Optimization

### Map Rendering
- **OSM tiles:** Cached by browser (HTTP cache headers)
- **Pins:** Rendered as custom markers (O(n) where n = events)
- **Throttle:** Debounce prevents excessive API calls

### API Calls
- **Smart skip:** Avoids reloads when unnecessary (<100m moves)
- **Debounce:** 500ms reduces rapid pan/zoom spam
- **Cache:** 5-minute in-memory cache (future feature)

### Memory
- **Dispose:** Cancels timers, subscriptions, listeners
- **No leaks:** Verified with `dispose()` tests

---

## Future Improvements

**Out of Scope (Epic 05):**
- [ ] Manual location search (city/address input)
- [ ] Event clustering (many pins close together)
- [ ] Offline map caching
- [ ] Heatmap visualization
- [ ] Pagination with infinite scroll
- [ ] Favorite locations persistence
- [ ] Custom tile styles (brand colors)
- [ ] Traffic/routing overlays

---

## Related Documentation

- **Epic Status:** `docs/automations/EPIC-05-STATUS-REPORT.md`
- **SDK Decision:** `docs/design/epic-05/map-sdk-decision.md`
- **PRs:** #99, #100, #101, #102, #103, #108

---

## Support

**Issues:** https://github.com/functionalbox/front/issues  
**Epic:** #71  
**Contact:** @fbxjnotaro

