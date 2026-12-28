from __future__ import annotations

import json
from collections.abc import Iterator
from datetime import datetime
from pathlib import Path
from urllib.parse import urlsplit

import httpx

from fbx_crawler.batch import Report
from fbx_crawler.events import SourceEvent
from fbx_crawler.pages import events_from_page
from fbx_crawler.policy import HostGate


def collect_page(gate: HostGate, url: str, report: Report) -> Iterator[SourceEvent]:
    """Fetch one event page through the gate. Yields its events or records why it yielded none."""
    fetched = gate.fetch(url)
    if isinstance(fetched, str):
        report.skip(url, fetched)
        return
    if fetched.status != 200:
        report.skip(url, f"page_status_{fetched.status}")
        return
    if gate.page_forbids(fetched):
        report.skip(url, "terms_forbid")
        return
    content_type = fetched.headers.get("content-type", "")
    if "json" in content_type or fetched.text.lstrip().startswith(("[", "{")):
        try:
            events = list(_json_events(fetched.text, url))
        except (ValueError, AttributeError, TypeError):
            report.skip(url, "invalid_json")
            return
    else:
        events = events_from_page(url, fetched.text)
    if not events:
        report.skip(url, "no_event_data")
        return
    yield from events


class SourcesFileError(ValueError):
    pass


def read_sources(path: Path) -> list[str]:
    try:
        lines = path.read_text(encoding="utf-8").splitlines()
    except (OSError, UnicodeDecodeError) as exc:
        raise SourcesFileError(f"cannot read --sources-file {path}: {exc.strerror or exc}") from None
    urls: list[str] = []
    for number, line in enumerate(lines, start=1):
        url = line.strip()
        if not url or url.startswith("#"):
            continue
        parts = urlsplit(url)
        if parts.scheme not in {"http", "https"} or not parts.hostname or any(c.isspace() for c in url):
            raise SourcesFileError(f"--sources-file line {number} is not an http(s) URL")
        if url not in urls:
            urls.append(url)
    if not urls:
        raise SourcesFileError("--sources-file lists no URL")
    return urls


class SourcesFileCollector:
    def __init__(self, report: Report, urls: list[str]) -> None:
        self.report = report
        self.urls = urls

    def __call__(self, client: httpx.Client) -> Iterator[SourceEvent]:
        gate = HostGate(client)
        for url in self.urls:
            yield from collect_page(gate, url, self.report)


def _json_events(text: str, source_url: str) -> Iterator[SourceEvent]:
    payload = json.loads(text)
    rows = payload if isinstance(payload, list) else payload.get("events", [])
    for item in rows:
        if not isinstance(item, dict):
            continue
        yield SourceEvent(
            source_id=str(item.get("source_id") or ""),
            source_url=str(item.get("source_url") or source_url),
            source_name=str(item.get("source_name") or ""),
            source_locale=item.get("source_locale") or "de",
            title=str(item.get("title") or ""),
            from_datetime=_when(item.get("from_datetime")),
            to_datetime=_when(item.get("to_datetime")),
            price_cents=item.get("price_cents"),
            latitude=item.get("latitude"),
            longitude=item.get("longitude"),
            description=str(item.get("description") or ""),
            location=str(item.get("location") or ""),
            timezone=str(item.get("timezone") or "Europe/Zurich"),
            currency=str(item.get("currency") or "CHF"),
            kind=item.get("kind"),
            tags=tuple(item.get("tags") or ()),
            free_entry=item.get("free_entry"),
            free_food=item.get("free_food"),
            free_drink=item.get("free_drink"),
            free_offer=str(item.get("free_offer") or ""),
            is_all_day=bool(item.get("is_all_day", False)),
        )


def _when(value: object) -> datetime | None:
    if isinstance(value, datetime):
        return value
    if isinstance(value, str) and value:
        return datetime.fromisoformat(value)
    return None
