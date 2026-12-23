from __future__ import annotations

import json
from collections.abc import Iterator
from datetime import datetime

import httpx

from fbx_crawler.batch import Report
from fbx_crawler.events import SourceEvent
from fbx_crawler.pages import events_from_page
from fbx_crawler.policy import HostGate


class AuthorizedCollector:
    def __init__(self, report: Report, source_url: str | None) -> None:
        self.report = report
        self.source_url = source_url

    def __call__(self, client: httpx.Client) -> Iterator[SourceEvent]:
        if not self.source_url:
            raise RuntimeError("AUTHORIZED_SOURCE_URL is not set")
        gate = HostGate(client)
        fetched = gate.fetch(self.source_url)
        if isinstance(fetched, str):
            self._skip(self.source_url, fetched)
            return
        if fetched.status != 200:
            self._skip(self.source_url, f"page_status_{fetched.status}")
            return
        if gate.page_forbids(fetched):
            self._skip(self.source_url, "terms_forbid")
            return
        content_type = fetched.headers.get("content-type", "")
        if "json" in content_type or fetched.text.lstrip().startswith(("[", "{")):
            yield from _json_events(fetched.text, self.source_url)
            return
        events = events_from_page(self.source_url, fetched.text)
        if not events:
            self._skip(self.source_url, "no_event_data")
            return
        yield from events

    def _skip(self, url: str, reason: str) -> None:
        self.report.rejected.append({"source_id": url, "source_url": url, "reason": reason})


def _json_events(text: str, source_url: str) -> Iterator[SourceEvent]:
    payload = json.loads(text)
    rows = payload if isinstance(payload, list) else payload.get("events", [])
    for item in rows:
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
            is_all_day=bool(item.get("is_all_day", False)),
        )


def _when(value: object) -> datetime | None:
    if isinstance(value, datetime):
        return value
    if isinstance(value, str) and value:
        return datetime.fromisoformat(value)
    return None
