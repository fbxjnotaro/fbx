"""Supported locales — Phase 1 constant; Phase 2 moves to DB."""

from __future__ import annotations

DEFAULT_LOCALE = "en"

SUPPORTED_LOCALES: tuple[str, ...] = ("en", "de", "fr", "it", "es")

# Regional codes map to base language until Phase 2c
REGIONAL_FALLBACK: dict[str, str] = {
    "de-ch": "de",
    "de-de": "de",
    "fr-ch": "fr",
    "fr-fr": "fr",
    "it-it": "it",
    "it-ch": "it",
    "es-es": "es",
}

LANGUAGE_CATALOG: tuple[dict[str, str], ...] = (
    {"code": "en", "name": "English", "native_name": "English", "flag_emoji": "🇺🇸"},
    {"code": "de", "name": "German", "native_name": "Deutsch", "flag_emoji": "🇩🇪"},
    {"code": "fr", "name": "French", "native_name": "Français", "flag_emoji": "🇫🇷"},
    {"code": "it", "name": "Italian", "native_name": "Italiano", "flag_emoji": "🇮🇹"},
    {"code": "es", "name": "Spanish", "native_name": "Español", "flag_emoji": "🇪🇸"},
)


def normalize_locale_tag(tag: str) -> str:
    return tag.strip().lower().replace("_", "-")


def resolve_locale(requested: str | None) -> str:
    """Map browser/user tag to a supported locale, with fallback to en."""
    if not requested:
        return DEFAULT_LOCALE

    normalized = normalize_locale_tag(requested)
    if normalized in SUPPORTED_LOCALES:
        return normalized

    base = normalized.split("-", 1)[0]
    if base in SUPPORTED_LOCALES:
        return base

    if normalized in REGIONAL_FALLBACK:
        return REGIONAL_FALLBACK[normalized]

    return DEFAULT_LOCALE


def is_supported_locale(code: str | None) -> bool:
    if code is None:
        return True
    return normalize_locale_tag(code) in SUPPORTED_LOCALES
