import json
from urllib.request import Request

from fbx_platform.config import get_settings
from fbx_platform.geocode import geocode_place, reset_geocode_state


class _FakeResponse:
    def __init__(self, payload):
        self._body = json.dumps(payload).encode("utf-8")

    def read(self) -> bytes:
        return self._body

    def __enter__(self):
        return self

    def __exit__(self, *_args):
        return False


def test_nominatim_lookup_sends_user_agent_and_caches(monkeypatch):
    reset_geocode_state()
    calls: list[Request] = []

    def fake_urlopen(request: Request, timeout: float):
        calls.append(request)
        assert timeout == 8
        return _FakeResponse([{"lat": "46.2044", "lon": "6.1432"}])

    monkeypatch.setattr("fbx_platform.geocode._urlopen", fake_urlopen)

    first = geocode_place("Geneva, Switzerland", "fr")
    second = geocode_place("  geneva,   switzerland ", "fr")

    assert first == (46.2044, 6.1432)
    assert second == first
    assert len(calls) == 1
    assert calls[0].get_header("User-agent") == get_settings().nominatim_user_agent
    assert "nominatim.openstreetmap.org/search?" in calls[0].full_url
    assert "q=Geneva" in calls[0].full_url


def test_nominatim_waits_between_uncached_requests(monkeypatch):
    reset_geocode_state()
    sleeps: list[float] = []
    monkeypatch.setattr(get_settings(), "nominatim_min_interval_seconds", 1.0)
    monkeypatch.setattr("fbx_platform.geocode.time.sleep", lambda seconds: sleeps.append(seconds))

    def fake_urlopen(request: Request, timeout: float):
        query = "lausanne" if "Lausanne" in request.full_url else "geneva"
        lat = "46.5197" if query == "lausanne" else "46.2044"
        lon = "6.6323" if query == "lausanne" else "6.1432"
        return _FakeResponse([{"lat": lat, "lon": lon}])

    monkeypatch.setattr("fbx_platform.geocode._urlopen", fake_urlopen)

    assert geocode_place("Geneva") == (46.2044, 6.1432)
    assert geocode_place("Lausanne") == (46.5197, 6.6323)
    assert sleeps and sleeps[0] > 0


def test_empty_nominatim_result_is_a_miss(monkeypatch):
    reset_geocode_state()
    monkeypatch.setattr(
        "fbx_platform.geocode._urlopen",
        lambda request, timeout: _FakeResponse([]),
    )
    assert geocode_place("not a real place xyz") is None
