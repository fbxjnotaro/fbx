from __future__ import annotations

import json
import threading
import time
from typing import Any
from urllib.error import URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from fbx_platform.config import get_settings

_TIMEOUT_SECONDS = 8
_lock = threading.Lock()
_cache: dict[str, tuple[float, float] | None] = {}
_last_request_at = 0.0


class GeocodeUnavailable(Exception):
    """Nominatim could not be reached or returned an unusable response."""


def reset_geocode_state() -> None:
    global _last_request_at
    with _lock:
        _cache.clear()
        _last_request_at = 0.0


def coordinate_blank(value: Any) -> bool:
    if value is None:
        return True
    return isinstance(value, str) and not value.strip()


def both_coordinates_blank(values: dict[str, Any]) -> bool:
    return coordinate_blank(values.get("latitude")) and coordinate_blank(values.get("longitude"))


def location_text(values: dict[str, Any]) -> str:
    raw = values.get("location")
    if raw is None:
        return ""
    return str(raw).strip()


def _cache_key(query: str, locale: str) -> str:
    return f"{locale}\n{' '.join(query.split()).lower()}"


def _valid_pair(lat: Any, lon: Any) -> tuple[float, float] | None:
    try:
        latitude = float(lat)
        longitude = float(lon)
    except (TypeError, ValueError):
        return None
    if latitude != latitude or longitude != longitude:
        return None
    if not (-90 <= latitude <= 90 and -180 <= longitude <= 180):
        return None
    return latitude, longitude


def _urlopen(request: Request, timeout: float):
    return urlopen(request, timeout=timeout)


def _wait_for_slot(min_interval: float) -> None:
    global _last_request_at
    if min_interval <= 0:
        _last_request_at = time.monotonic()
        return
    now = time.monotonic()
    wait = min_interval - (now - _last_request_at)
    if wait > 0:
        time.sleep(wait)
        now = time.monotonic()
    _last_request_at = now


def _lookup(query: str, locale: str) -> tuple[float, float] | None:
    settings = get_settings()
    params = urlencode(
        {
            "q": query,
            "format": "jsonv2",
            "limit": "1",
            "accept-language": locale or "en",
        }
    )
    request = Request(
        f"{settings.nominatim_url.rstrip('/')}/search?{params}",
        headers={
            "User-Agent": settings.nominatim_user_agent,
            "Accept": "application/json",
        },
        method="GET",
    )
    key = _cache_key(query, locale)
    with _lock:
        if key in _cache:
            return _cache[key]
        _wait_for_slot(settings.nominatim_min_interval_seconds)
        try:
            with _urlopen(request, _TIMEOUT_SECONDS) as response:
                payload = json.loads(response.read().decode("utf-8"))
        except (URLError, TimeoutError, json.JSONDecodeError, OSError, ValueError) as exc:
            raise GeocodeUnavailable from exc
    if not isinstance(payload, list):
        raise GeocodeUnavailable
    if not payload:
        return None
    first = payload[0]
    if not isinstance(first, dict):
        return None
    return _valid_pair(first.get("lat"), first.get("lon"))


def geocode_place(query: str, locale: str | None = None) -> tuple[float, float] | None:
    text = query.strip()
    if not text:
        return None
    language = (locale or "en").strip().lower() or "en"
    key = _cache_key(text, language)
    with _lock:
        if key in _cache:
            return _cache[key]
    try:
        found = _lookup(text, language)
    except GeocodeUnavailable:
        return None
    with _lock:
        _cache[key] = found
    return found
