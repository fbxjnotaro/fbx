from __future__ import annotations

import time
from dataclasses import dataclass, field
from urllib.parse import urlsplit
from urllib.robotparser import RobotFileParser

import httpx

from fbx_crawler.proxy import USER_AGENT

_DENIAL = frozenset({401, 403, 407, 429})
_CAPTCHA = (
    "g-recaptcha",
    "h-captcha",
    "hcaptcha",
    "cf-challenge",
    "cf-turnstile",
    "captcha",
)
_PROHIBITIONS = (
    "scraping is prohibited",
    "scraping prohibited",
    "no scraping",
    "automated collection is prohibited",
    "automated access is prohibited",
    "crawling is prohibited",
    "crawling is not permitted",
    "republication is prohibited",
    "republication without permission",
    "reproduction without written",
    "reproduction prohibited",
    "schriftliche zustimmung",
    "schriftliche einwilligung",
    "ohne vorherige schriftliche",
    "ohne schriftliche zustimmung",
    "darf nicht vervielfältigt",
    "vervielfältigung untersagt",
    "keine automatisierte",
    "scraping interdit",
    "reproduction interdite",
)
_TERMS_HINTS = ("impressum", "terms", "nutzung", "agb", "legal", "conditions", "datenschutz")


@dataclass
class Page:
    url: str
    status: int
    headers: httpx.Headers
    text: str


@dataclass
class HostGate:
    client: httpx.Client
    stopped: set[str] = field(default_factory=set)
    robots: dict[str, RobotFileParser | None] = field(default_factory=dict)
    delay: dict[str, float] = field(default_factory=dict)
    last_fetch: dict[str, float] = field(default_factory=dict)
    terms_forbid: dict[str, bool] = field(default_factory=dict)

    def allowed(self, url: str) -> str | None:
        host = _host(url)
        if host in self.stopped:
            return "host_stopped"
        robots = self._robots(url)
        if robots is None:
            return "robots_unavailable"
        if not robots.can_fetch(USER_AGENT, url):
            return "robots_disallow"
        return None

    def fetch(self, url: str) -> Page | str:
        blocked = self.allowed(url)
        if blocked:
            return blocked
        return self._get(url)

    def fetch_unchecked(self, url: str) -> Page | str:
        host = _host(url)
        if host in self.stopped:
            return "host_stopped"
        return self._get(url)

    def page_forbids(self, page: Page) -> bool:
        if _forbids(page.text):
            return True
        host = _host(page.url)
        if host in self.terms_forbid:
            return self.terms_forbid[host]
        terms = _terms_url(page)
        if terms is None:
            self.terms_forbid[host] = False
            return False
        fetched = self.fetch(terms)
        if isinstance(fetched, str):
            self.terms_forbid[host] = fetched in {"host_stopped", "robots_disallow", "robots_unavailable"}
            return self.terms_forbid[host]
        forbidden = _forbids(fetched.text)
        self.terms_forbid[host] = forbidden
        return forbidden

    def _robots(self, url: str) -> RobotFileParser | None:
        parts = urlsplit(url)
        origin = f"{parts.scheme}://{parts.netloc}"
        if origin in self.robots:
            return self.robots[origin]
        robots_url = f"{origin}/robots.txt"
        fetched = self.fetch_unchecked(robots_url)
        if isinstance(fetched, str):
            self.robots[origin] = None
            return None
        if fetched.status in {401, 403} or fetched.status >= 500:
            self.robots[origin] = None
            return None
        parser = RobotFileParser()
        parser.parse(fetched.text.splitlines() if fetched.status == 200 else [])
        delay = parser.crawl_delay(USER_AGENT)
        if delay:
            self.delay[origin] = min(float(delay), 10.0)
        self.robots[origin] = parser
        return parser

    def _get(self, url: str) -> Page | str:
        host = _host(url)
        self._wait(url)
        try:
            response = self.client.get(url)
        except httpx.HTTPError:
            return "fetch_failed"
        self.last_fetch[host] = time.monotonic()
        page = Page(url=str(response.url), status=response.status_code, headers=response.headers, text=response.text)
        if response.headers.get("Retry-After") or response.status_code in _DENIAL or _captcha(page):
            self.stopped.add(host)
            return "host_stopped"
        return page

    def _wait(self, url: str) -> None:
        parts = urlsplit(url)
        origin = f"{parts.scheme}://{parts.netloc}"
        delay = self.delay.get(origin)
        previous = self.last_fetch.get(_host(url))
        if delay and previous is not None:
            remaining = delay - (time.monotonic() - previous)
            if remaining > 0:
                time.sleep(remaining)


def _host(url: str) -> str:
    return urlsplit(url).netloc.lower()


def _captcha(page: Page) -> bool:
    sample = page.text[:20000].lower()
    title = _title(sample)
    return "captcha" in title or any(marker in sample for marker in _CAPTCHA if marker != "captcha")


def _title(html: str) -> str:
    start = html.find("<title")
    if start < 0:
        return ""
    start = html.find(">", start)
    end = html.find("</title>", start)
    if start < 0 or end < 0:
        return ""
    return html[start + 1 : end]


def _forbids(text: str) -> bool:
    folded = " ".join(text.lower().split())
    return any(phrase in folded for phrase in _PROHIBITIONS)


def _terms_url(page: Page) -> str | None:
    lowered = page.text.lower()
    for hint in _TERMS_HINTS:
        marker = f'href="'
        index = 0
        while True:
            found = lowered.find(marker, index)
            if found < 0:
                break
            start = found + len(marker)
            end = page.text.find('"', start)
            if end < 0:
                break
            href = page.text[start:end]
            index = end + 1
            if hint in href.lower():
                absolute = httpx.URL(page.url).join(href)
                if absolute.host == urlsplit(page.url).hostname:
                    return str(absolute)
    return None
