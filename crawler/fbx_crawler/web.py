from __future__ import annotations

from collections.abc import Iterator

import httpx

from fbx_crawler.batch import Report
from fbx_crawler.events import SourceEvent
from fbx_crawler.pages import events_from_page
from fbx_crawler.policy import HostGate
from fbx_crawler.search import MAX_CANDIDATES, QUERIES, SEARCH_URL, result_links, search_url


class WebCollector:
    def __init__(self, report: Report, search_base: str | None = None) -> None:
        self.report = report
        self.search_base = search_base or SEARCH_URL

    def __call__(self, client: httpx.Client) -> Iterator[SourceEvent]:
        gate = HostGate(client)
        seen: set[str] = set()
        for query in QUERIES:
            if len(seen) >= MAX_CANDIDATES:
                break
            for url in self._search(gate, query):
                if url in seen or len(seen) >= MAX_CANDIDATES:
                    continue
                seen.add(url)
                yield from self._collect(gate, url)

    def _search(self, gate: HostGate, query: str) -> list[str]:
        url = search_url(self.search_base, query)
        fetched = gate.fetch(url)
        if isinstance(fetched, str):
            self._skip(url, fetched)
            return []
        if fetched.status != 200:
            self._skip(url, f"search_status_{fetched.status}")
            return []
        return result_links(fetched.text, url)

    def _collect(self, gate: HostGate, url: str) -> Iterator[SourceEvent]:
        fetched = gate.fetch(url)
        if isinstance(fetched, str):
            self._skip(url, fetched)
            return
        if fetched.status != 200:
            self._skip(url, f"page_status_{fetched.status}")
            return
        if gate.page_forbids(fetched):
            self._skip(url, "terms_forbid")
            return
        events = events_from_page(url, fetched.text)
        if not events:
            self._skip(url, "no_event_data")
            return
        yield from events

    def _skip(self, url: str, reason: str) -> None:
        self.report.rejected.append({"source_id": url, "source_url": url, "reason": reason})
