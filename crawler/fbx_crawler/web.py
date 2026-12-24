from __future__ import annotations

from collections.abc import Iterator
from urllib.parse import urlsplit

import httpx

from fbx_crawler.batch import Report
from fbx_crawler.collect import collect_page
from fbx_crawler.events import SourceEvent
from fbx_crawler.policy import HostGate
from fbx_crawler.search import MAX_CANDIDATES, QUERIES, SEARCH_URL, result_links, search_url


class DiscoveryFailed(Exception):
    """The search step itself failed, so an empty batch says nothing about the events."""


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
                yield from collect_page(gate, url, self.report)
        if not seen:
            raise DiscoveryFailed(
                f"search_empty: {_host(self.search_base)} answered HTTP 200 with no result links"
                f" for {len(QUERIES)} queries; no candidate page was found"
            )

    def _search(self, gate: HostGate, query: str) -> list[str]:
        url = search_url(self.search_base, query)
        fetched = gate.fetch(url)
        reason = fetched if isinstance(fetched, str) else None
        if reason is None and fetched.status != 200:
            reason = f"search_status_{fetched.status}"
        if reason is not None:
            self.report.skip(url, reason)
            raise DiscoveryFailed(
                f"search_blocked: {_host(self.search_base)} gave an unexpected search response ({reason});"
                " discovery stopped and nothing was published"
            )
        return result_links(fetched.text, url)


def _host(url: str) -> str:
    return urlsplit(url).netloc
