# Map Home - Testing Guide

**Epic 05 - Geolocation & Events Discovery**  
**Last Updated:** November 25, 2026

---

## Test Strategy

This guide covers manual and automated testing for Map Home across all cards (C8-C15).

---

## Automated Tests

### Test Coverage Summary

| Test Suite | File | Tests | Coverage |
|-------------|------|-------|----------|
| **Location Service** | `test/services/location_service_test.dart` | 7 | 100% |
| **Map Preferences** | `test/services/map_preferences_service_test.dart` | 7 | 100% |
| **Events API (Mock)** | `test/services/events_api_service_test.dart` | 7 | Mock flow |
| **Events API (Real)** | `test/services/events_api_service_test.dart` | 7 | Real API flow |
| **Location Button** | `test/widgets/map/current_location_button_test.dart` | 6 | 100% |
| **Radius Slider** | `test/widgets/map/radius_slider_test.dart` | 6 | 100% |
| **Pan/Zoom Logic** | `test/views/map_screen_pan_zoom_test.dart` | 5 | Core logic |

**Total:** 45 unit/widget tests

---

### Running Tests

#### All Tests
```bash
flutter test
```

#### Specific Test File
```bash
flutter test test/services/events_api_service_test.dart
```

#### With Coverage
```bash
flutter test --coverage
genhtml coverage/lcov.info -o coverage/html
open coverage/html/index.html
```

#### Watch Mode
```bash
flutter test --watch
```

---

### Test Descriptions

#### **LocationService Tests** (7 tests)

1. **Returns location when permission granted**
   - Mock: Permission granted → GPS coordinates returned
   - Verifies: `LatLng` object with valid lat/lng

2. **Returns null when permission denied**
   - Mock: Permission denied
   - Verifies: Returns `null`, no crash

3. **Returns null when permission restricted**
   - Mock: Permission restricted (iOS)
   - Verifies: Returns `null`

4. **Returns null when permanently denied**
   - Mock: Permanently denied (Android)
   - Verifies: Returns `null`, fallback required

5. **Times out after 10 seconds**
   - Mock: GPS hangs forever
   - Verifies: Returns `null` after timeout

6. **Handles PermissionDeniedException**
   - Mock: Geolocator throws exception
   - Verifies: Returns `null`, no crash

7. **Handles LocationServiceDisabledException**
   - Mock: GPS disabled in device settings
   - Verifies: Returns `null`

---

#### **MapPreferencesService Tests** (7 tests)

1. **Returns default radius when not set (2.5 km)**
   - First run: No saved preference
   - Verifies: Returns 2.5 km

2. **Saves and retrieves radius**
   - Save: 5.0 km
   - Load: Returns 5.0 km

3. **Clamps to minimum (1.0 km)**
   - Save: 0.5 km (invalid)
   - Load: Returns 1.0 km

4. **Clamps to maximum (10.0 km)**
   - Save: 15.0 km (invalid)
   - Load: Returns 10.0 km

5. **Clamps persisted invalid values on get**
   - Manually save: 999.0 km
   - Load: Returns 10.0 km (clamped)

6. **Provides correct min/max/default constants**
   - Verifies: `minRadiusKm == 1.0`, `maxRadiusKm == 10.0`, `defaultRadiusKm == 2.5`

7. **Persists across multiple gets**
   - Save: 7.5 km
   - Load 3 times: All return 7.5 km

---

#### **EventsApiService Tests - Mock Mode** (7 tests)

1. **Returns results with valid params**
   - Query: Geneva, 2.5 km
   - Verifies: Returns events within radius

2. **Filters by radius (1 km vs 10 km)**
   - Query: Same location, different radii
   - Verifies: Fewer events at 1 km, more at 10 km

3. **Validates radius range (throws ArgumentError)**
   - Query: Radius 0.5 km (invalid)
   - Verifies: Throws `ArgumentError`

4. **Filters by tags correctly**
   - Query: Tags `['music']`
   - Verifies: Only events with `music` tag returned

5. **Completes within timeout**
   - Query: Normal request
   - Verifies: Completes in <10 seconds

6. **EventSearchResult structure**
   - Query: Normal request
   - Verifies: `events`, `total`, `hasMore` fields present

7. **Different locations return different results**
   - Query: Geneva vs Paris
   - Verifies: Different event sets

---

#### **EventsApiService Tests - Real API Mode** (7 tests)

1. **Parses 200 OK response correctly**
   - Mock: API returns valid JSON
   - Verifies: Events parsed to `MapEventFixture` list

2. **Throws exception on 400 without retry**
   - Mock: API returns 400 Bad Request
   - Verifies: Exception thrown, **no retry attempts**

3. **Returns empty list on 404**
   - Mock: API returns 404 Not Found
   - Verifies: Returns `EventSearchResult` with empty events list

4. **Retries on 500 Server Error (4 attempts total)**
   - Mock: API returns 500 on all attempts
   - Verifies: 4 HTTP calls (1 original + 3 retries), exception thrown

5. **Retries on timeout**
   - Mock: API times out
   - Verifies: Retry logic triggered

6. **Sends correct query params with tags**
   - Mock: API called with tags `['music', 'outdoor']`
   - Verifies: URL contains `?lat=...&lng=...&radius=...&tags=music,outdoor`

7. **Retry succeeds after 500**
   - Mock: API returns 500, then 200 on retry
   - Verifies: Returns events on 2nd attempt

---

#### **CurrentLocationButton Tests** (6 tests)

1. **Renders with `my_location` icon when not active**
   - State: `isActive: false`
   - Verifies: Icon is `Icons.my_location`

2. **Renders with `gps_fixed` icon when active**
   - State: `isActive: true`
   - Verifies: Icon is `Icons.gps_fixed`

3. **Calls `onTap` when enabled and tapped**
   - State: `enabled: true`
   - Action: Tap button
   - Verifies: `onTap` callback called

4. **Does not call `onTap` when disabled**
   - State: `enabled: false`
   - Action: Tap button
   - Verifies: `onTap` callback **not** called

5. **Shows coral color when enabled**
   - State: `enabled: true`
   - Verifies: Background color is `#FF5E3A`

6. **Shows grey color when disabled**
   - State: `enabled: false`
   - Verifies: Background color is grey

7. **Has correct size (48x48 px)**
   - Verifies: Widget dimensions

---

#### **RadiusSlider Tests** (6 tests)

1. **Renders with correct initial value**
   - State: `initialValue: 3.5`
   - Verifies: Slider shows "3.5 km"

2. **Shows min and max labels**
   - Verifies: "1 km" and "10 km" labels visible

3. **Calls `onChanged` when slider moves**
   - Action: Drag to 7.0
   - Verifies: `onChanged(7.0)` called

4. **Displays value with one decimal place**
   - Values: 2.5, 5.0, 7.3
   - Verifies: Formatted as "X.X km"

5. **Renders coral color theme**
   - Verifies: Active track/thumb color is `#FF5E3A`

6. **Has correct number of divisions (18)**
   - Range: 1.0 - 10.0, step 0.5
   - Verifies: 18 divisions (10 - 1) / 0.5

---

#### **MapScreen Pan/Zoom Tests** (5 tests)

1. **Builds without errors**
   - Verifies: Widget renders

2. **Shows loading indicator initially**
   - State: `_isLoadingEvents: true`
   - Verifies: Loading indicator visible

3. **Debounce timer initialized**
   - Verifies: `_debounceTimer` created

4. **Map event listener setup**
   - Verifies: `_mapEventSubscription` created

5. **Cleanup on dispose**
   - Action: Dispose widget
   - Verifies: Timer canceled, subscription canceled, no leaks

---

## Manual Testing

### Test Environment Setup

**Prerequisites:**
- Flutter SDK: 3.x
- Chrome browser (for web testing)
- iOS Simulator / Android Emulator (for mobile testing)
- Access to staging API (optional for real API testing)

---

### Test Scenarios

#### **C8: Location Permission & Real Geolocation**

**Scenario 1: Grant Permission**

1. Run app: `flutter run -d chrome --dart-define-from-file=defines.local.json`
2. Navigate to Map Home (first tab)
3. Browser prompts: "Allow location access?"
4. Click **Allow**

**Expected:**
- ✅ Map centers on real user location
- ✅ Blue user dot appears at location
- ✅ Coral radius circle drawn around user
- ✅ Location button enabled (coral)

**Scenario 2: Deny Permission**

1. Clear browser permissions: Chrome Settings → Site Settings → Location
2. Reload app
3. Click **Block** when prompted

**Expected:**
- ✅ Map centers on Geneva (46.2044, 6.1432) fallback
- ✅ Orange banner: "Localização não disponível"
- ✅ Location button disabled (grey)

---

#### **C9: Current Location Button**

**Scenario 1: Recenter with Permission**

1. Grant location permission
2. Pan map away from user location
3. Tap location button (bottom-right FAB)

**Expected:**
- ✅ Map smoothly animates back to user location
- ✅ Zoom adjusts to 14.0
- ✅ Icon changes to `gps_fixed` (active state)

**Scenario 2: Disabled Button**

1. Deny location permission
2. Try tapping location button

**Expected:**
- ✅ Button is grey (disabled)
- ✅ No action on tap

---

#### **C10: Adjustable Radius Slider**

**Scenario 1: Adjust Radius**

1. Open Map Home
2. Locate radius slider (bottom-left)
3. Current value: "2.5 km"
4. Drag to 5.0 km

**Expected:**
- ✅ Label updates: "5.0 km"
- ✅ Coral circle resizes to 5 km radius
- ✅ Events reload (check network tab)

**Scenario 2: Persistence**

1. Set radius to 7.5 km
2. Close app
3. Reopen app → Navigate to Map Home

**Expected:**
- ✅ Slider shows "7.5 km" (restored from SharedPreferences)
- ✅ Circle drawn at 7.5 km

**Scenario 3: Min/Max Bounds**

1. Drag slider to minimum (left edge)
2. Verify: "1.0 km"
3. Drag slider to maximum (right edge)
4. Verify: "10.0 km"

---

#### **C11: API Integration**

**Scenario 1: Mock Data (Local)**

1. Run: `flutter run -d chrome --dart-define-from-file=defines.local.json`
2. Navigate to Map Home

**Expected:**
- ✅ 8 fixture events appear as coral pins
- ✅ ~800ms loading delay (simulated)
- ✅ No actual network requests (check DevTools)

**Scenario 2: Real API (Staging)**

1. Run: `flutter run -d chrome --dart-define-from-file=defines.contabo-staging.json`
2. Navigate to Map Home
3. Open DevTools → Network tab
4. Watch for `GET /v1/events/search`

**Expected:**
- ✅ Request sent with `lat`, `lng`, `radius` params
- ✅ Response: `{ events: [...], total, hasMore }`
- ✅ Events rendered as pins on map
- ✅ Loading indicator (top-right) during fetch

**Scenario 3: Error Handling**

1. Run with staging config
2. Disconnect network
3. Navigate to Map Home

**Expected:**
- ✅ Error state shown: "Erro ao carregar eventos"
- ✅ Message: "Sem conexão"
- ✅ Button: "Tentar novamente"
- ✅ Tap button → retry request

**Scenario 4: Empty Results**

1. Set radius to 1.0 km in unpopulated area
2. Wait for load

**Expected:**
- ✅ Empty state: "Nenhum evento por aqui"
- ✅ Icon: 🧭
- ✅ Suggestion: "Tente aumentar o raio"

---

#### **C12: Dynamic Pan/Zoom Updates**

**Scenario 1: Small Pan (Smart Skip)**

1. Load Map Home with events
2. Pan map **slowly** (~50 meters)
3. Wait 500ms

**Expected:**
- ❌ **No reload** (moved <100m threshold)
- ✅ Events stay visible
- ✅ No loading indicator

**Scenario 2: Large Pan (Reload)**

1. Pan map **far** (>100 meters)
2. Wait 500ms after stopping

**Expected:**
- ✅ Loading indicator appears (top-right)
- ✅ Network request sent
- ✅ Events update for new area

**Scenario 3: Rapid Pan (Debounce)**

1. Pan map rapidly for 3 seconds
2. Stop

**Expected:**
- ✅ **Only 1 reload** (debounced to 500ms after last move)
- ✅ Not 10+ reloads (spam prevented)

**Scenario 4: Zoom (Smart Skip)**

1. Zoom in/out without panning
2. Wait 500ms

**Expected:**
- ❌ **No reload** (center unchanged)

---

#### **C14: Real API Integration + Error States**

**Scenario 1: Retry Logic**

1. Configure staging API to return 500 error (or disconnect temporarily)
2. Load Map Home
3. Watch network tab

**Expected:**
- ✅ 4 total requests (1 original + 3 retries)
- ✅ Delays: 1s, 2s, 4s (exponential backoff)
- ✅ Error state shown after final failure

**Scenario 2: 400 Error (No Retry)**

1. Manually trigger 400 error (invalid params)
2. Watch network tab

**Expected:**
- ✅ **1 request only** (no retry on client error)
- ✅ Error state: "Parâmetros inválidos"

---

#### **C15: End-to-End Validation**

**Full Flow Test:**

1. Run staging: `flutter run -d chrome --dart-define-from-file=defines.contabo-staging.json`
2. **Location:**
   - Grant permission → map centers on user
   - Deny permission → fallback to Geneva
3. **Recenter:**
   - Tap location button → smooth animation
4. **Radius:**
   - Adjust to 5 km → circle resizes, events reload
   - Close and reopen → radius restored
5. **Filters:**
   - Tap "music" chip → only music events
   - Tap again → all events
6. **Pan/Zoom:**
   - Pan <100m → no reload
   - Pan >100m → reload after 500ms
   - Rapid pan → debounced to 1 reload
7. **Event Detail:**
   - Tap pin → overlay opens
   - Shows: title, description, time, venue, host
8. **Error Handling:**
   - Disconnect network → error state
   - Tap retry → reconnect and reload

**Success Criteria:**
- ✅ All features work
- ✅ No crashes
- ✅ Smooth UX (no lag, flickering, or freezes)
- ✅ Network requests are optimized (debounce, smart skip)

---

## Device Testing

### Web (Chrome)

```bash
flutter run -d chrome --dart-define-from-file=defines.contabo-staging.json
```

**Test:**
- ✅ Map renders with tiles
- ✅ Location permission prompt works
- ✅ Pins clickable
- ✅ Slider draggable
- ✅ Responsive layout (desktop width)

---

### iOS Simulator

```bash
flutter run -d iPhone
```

**Test:**
- ✅ Location permission dialog (iOS style)
- ✅ Map gestures (pan, zoom, pinch)
- ✅ Slider works with touch
- ✅ FAB button size correct (48x48 px)
- ✅ Overlay scrollable

---

### Android Emulator

```bash
flutter run -d emulator-5554
```

**Test:**
- ✅ Location permission dialog (Android style)
- ✅ Map gestures (pan, zoom, pinch)
- ✅ Slider works with touch
- ✅ FAB button size correct (48x48 px)
- ✅ Overlay scrollable

---

## Performance Testing

### Metrics to Track

| Metric | Target | How to Measure |
|--------|--------|----------------|
| **Initial load time** | <2s | Time to first render |
| **Tile load time** | <500ms | DevTools Network tab |
| **API response time** | <1s | DevTools Network tab |
| **Pan/zoom lag** | 60 FPS | Flutter DevTools Performance |
| **Memory usage** | <100 MB | Flutter DevTools Memory |
| **API call frequency** | <1/sec | DevTools Network tab |

---

### Load Testing

**Scenario: Many Events**

1. Load area with 100+ events
2. Pan/zoom around map

**Expected:**
- ✅ Pins render smoothly
- ✅ No lag when moving map
- ✅ Events not clustered yet (future feature)

**Note:** Clustering will be needed at scale (>500 events).

---

## Regression Testing Checklist

Before release, verify:

- [ ] All 45 unit tests pass
- [ ] Location permission flow (grant/deny)
- [ ] Recenter button (enabled/disabled)
- [ ] Radius slider (adjust, persist, restore)
- [ ] Tag filtering (toggle chips, API calls)
- [ ] Pan/zoom updates (debounce, smart skip)
- [ ] API integration (mock + real)
- [ ] Error states (network, empty, timeout)
- [ ] Loading states (discrete indicator)
- [ ] Event detail overlay (tap pin)
- [ ] No memory leaks (dispose cleanup)
- [ ] Cross-platform (web, iOS, Android)

---

## Known Issues

### 1. Math Import Missing (Compilation Error)

**Error:**
```
The method 'sin' isn't defined for the type 'double'.
```

**Fix:**
Add to `lib/views/internal/map_screen.dart` and `lib/services/events_api_service.dart`:
```dart
import 'dart:math' show pi, sin, cos, sqrt, atan2;
```

**Status:** 🔧 To be fixed in next PR

---

### 2. Manual Location Search Not Implemented

**Expected:** Fallback to city/address input when permission denied

**Current:** Fallback to Geneva hardcoded

**Status:** ⏳ Future feature (out of scope for Epic 05)

---

### 3. Event Clustering Not Implemented

**Expected:** Group nearby pins when zoomed out

**Current:** All pins rendered individually

**Status:** ⏳ Future optimization

---

## Test Automation CI/CD

### GitHub Actions (Recommended)

```yaml
name: Flutter Tests

on: [push, pull_request]

jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v2
      - uses: subosito/flutter-action@v2
      - run: flutter pub get
      - run: flutter test --coverage
      - run: genhtml coverage/lcov.info -o coverage/html
      - uses: actions/upload-artifact@v2
        with:
          name: coverage-report
          path: coverage/html
```

---

## Support

**Issues:** https://github.com/functionalbox/front/issues  
**Epic:** #71  
**Contact:** @fbxjnotaro

