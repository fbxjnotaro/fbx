from __future__ import annotations

from html.parser import HTMLParser
from urllib.parse import parse_qs, unquote, urljoin, urlsplit

SEARCH_URL = "https://html.duckduckgo.com/html/"

QUERIES = (
    "Rapperswil-Jona Veranstaltung Januar Februar 2027 Gratis Essen Getränk",
    "Rapperswil-Jona Sport Veranstaltung Januar Februar 2027",
    "Rapperswil-Jona Wellness Yoga Veranstaltung Januar Februar 2027",
    "Rapperswil event January February 2027 free food drink",
    "Rapperswil sport event January February 2027",
    "Rapperswil wellness event January February 2027",
)

MAX_CANDIDATES = 40


def search_url(base: str, query: str) -> str:
    separator = "&" if urlsplit(base).query else "?"
    return f"{base}{separator}q={query.replace(' ', '+')}"


def result_links(html: str, base: str) -> list[str]:
    parser = _Links()
    parser.feed(html)
    found: list[str] = []
    seen: set[str] = set()
    for href in parser.hrefs:
        url = _result_url(href, base)
        if url and url not in seen:
            seen.add(url)
            found.append(url)
    return found


class _Links(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.hrefs: list[str] = []
        self._result = False

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag != "a":
            return
        values = {key: value or "" for key, value in attrs}
        classes = values.get("class", "").split()
        href = values.get("href", "")
        if href and ("result__a" in classes or href.startswith(("http://", "https://", "//"))):
            self.hrefs.append(href)

    def handle_endtag(self, tag: str) -> None:
        if tag == "a":
            self._result = False


def _result_url(href: str, base: str) -> str | None:
    absolute = urljoin(base, href)
    parts = urlsplit(absolute)
    if parts.scheme not in {"http", "https"} or not parts.hostname:
        return None
    if parts.hostname.endswith("duckduckgo.com"):
        target = parse_qs(parts.query).get("uddg", [""])[0]
        if not target:
            return None
        absolute = unquote(target)
        parts = urlsplit(absolute)
        if parts.scheme not in {"http", "https"} or not parts.hostname:
            return None
    if parts.path.endswith("/robots.txt"):
        return None
    return absolute
