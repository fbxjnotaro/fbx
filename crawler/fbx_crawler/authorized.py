from __future__ import annotations

from collections.abc import Iterator

import httpx

from fbx_crawler.batch import Report
from fbx_crawler.collect import collect_page
from fbx_crawler.events import SourceEvent
from fbx_crawler.policy import HostGate


class AuthorizedCollector:
    def __init__(self, report: Report, source_url: str | None) -> None:
        self.report = report
        self.source_url = source_url

    def __call__(self, client: httpx.Client) -> Iterator[SourceEvent]:
        if not self.source_url:
            raise RuntimeError("AUTHORIZED_SOURCE_URL is not set")
        yield from collect_page(HostGate(client), self.source_url, self.report)
