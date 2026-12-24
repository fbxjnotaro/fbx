from __future__ import annotations

import http.client
import json
import socket
import threading
from collections.abc import Callable, Iterator
from datetime import datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit

import httpx
import pytest

from fbx_crawler.cli import main
from fbx_crawler.events import SourceEvent

_BASE = {
    "source_name": "Test fixture",
    "source_locale": "de",
    "description": "Fixture row, not a real event.",
    "location": "Seequai, Rapperswil-Jona",
    "latitude": 47.2267,
    "longitude": 8.8184,
    "from_datetime": "2027-01-16T09:00",
    "to_datetime": "2027-01-16T10:00",
    "price_cents": 0,
}

FIXTURE_EVENTS = [
    {
        **_BASE,
        "source_id": "fixture-yoga",
        "source_url": "https://fixture.invalid/yoga",
        "title": "Lake yoga",
        "kind": "wellness",
        "tags": ["yoga"],
        "free_entry": True,
        "free_drink": True,
    },
    {
        **_BASE,
        "source_id": "fixture-run",
        "source_url": "https://fixture.invalid/run",
        "title": "Evening run",
        "location": "Pfaeffikon SZ",
        "latitude": 47.2014,
        "longitude": 8.7787,
        "from_datetime": "2027-02-03T18:30",
        "to_datetime": "2027-02-03T19:30",
        "price_cents": 1500,
        "kind": "sport",
        "free_entry": False,
        "free_food": False,
        "free_drink": True,
    },
    {
        **_BASE,
        "source_id": "fixture-inject",
        "source_url": "https://fixture.invalid/inject",
        "title": '=HYPERLINK("https://fixture.invalid")',
        "description": "+41 55 000 00 00",
        "location": "  -Seedamm",
        "tags": ["@here"],
        "price_cents": 500,
        "kind": "sport",
    },
    {**_BASE, "source_id": "fixture-no-title", "source_url": "https://fixture.invalid/no-title", "title": ""},
    {**_BASE, "source_id": "fixture-no-end", "source_url": "https://fixture.invalid/no-end", "title": "No end", "to_datetime": None},
    {
        **_BASE,
        "source_id": "fixture-price-unknown",
        "source_url": "https://fixture.invalid/price-unknown",
        "title": "Price unknown",
        "price_cents": None,
    },
    {
        **_BASE,
        "source_id": "fixture-no-coordinates",
        "source_url": "https://fixture.invalid/no-coordinates",
        "title": "No coordinates",
        "latitude": None,
        "longitude": None,
    },
    {
        **_BASE,
        "source_id": "fixture-march",
        "source_url": "https://fixture.invalid/march",
        "title": "March",
        "from_datetime": "2027-03-05T09:00",
        "to_datetime": "2027-03-05T10:00",
    },
    {
        **_BASE,
        "source_id": "fixture-bern",
        "source_url": "https://fixture.invalid/bern",
        "title": "Bern",
        "location": "Bundesplatz, Bern",
        "latitude": 46.9466,
        "longitude": 7.4444,
    },
]


class FixtureSource:
    def __init__(self, url: str, on_event: Callable[[], None] | None = None) -> None:
        self.url = url
        self.on_event = on_event

    def __call__(self, client: httpx.Client) -> Iterator[SourceEvent]:
        response = client.get(self.url)
        response.raise_for_status()
        for item in response.json():
            if self.on_event:
                self.on_event()
            yield SourceEvent(
                **{
                    **item,
                    "from_datetime": _parse_datetime(item["from_datetime"]),
                    "to_datetime": _parse_datetime(item["to_datetime"]),
                    "tags": tuple(item.get("tags", ())),
                }
            )


def _parse_datetime(value: str | None) -> datetime | None:
    return datetime.fromisoformat(value) if value else None


class _Origin(BaseHTTPRequestHandler):
    def do_GET(self) -> None:
        self.server.requests.append({k.lower(): v for k, v in self.headers.items()})
        body = json.dumps(self.server.payload).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *args: object) -> None:
        pass


class _ForwardProxy(BaseHTTPRequestHandler):
    def do_GET(self) -> None:
        target = urlsplit(self.path)
        headers = {k: v for k, v in self.headers.items() if k.lower() not in ("connection", "proxy-connection")}
        headers["Via"] = "1.1 test-proxy"
        upstream = http.client.HTTPConnection(target.hostname, target.port, timeout=5)
        path = target.path or "/"
        if target.query:
            path = f"{path}?{target.query}"
        upstream.request("GET", path, headers=headers)
        response = upstream.getresponse()
        body = response.read()
        upstream.close()
        self.server.forwarded += 1
        self.send_response(response.status)
        self.send_header("Content-Type", response.getheader("Content-Type", ""))
        self.send_header("Content-Length", str(len(body)))
        retry_after = response.getheader("Retry-After")
        if retry_after:
            self.send_header("Retry-After", retry_after)
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *args: object) -> None:
        pass


def _serve(handler: type[BaseHTTPRequestHandler]) -> Iterator[ThreadingHTTPServer]:
    server = ThreadingHTTPServer(("127.0.0.1", 0), handler)
    server.requests = []
    server.forwarded = 0
    server.payload = FIXTURE_EVENTS
    thread = threading.Thread(target=server.serve_forever, kwargs={"poll_interval": 0.05}, daemon=True)
    thread.start()
    yield server
    server.shutdown()
    server.server_close()


@pytest.fixture
def origin() -> Iterator[ThreadingHTTPServer]:
    yield from _serve(_Origin)


@pytest.fixture
def proxy() -> Iterator[ThreadingHTTPServer]:
    yield from _serve(_ForwardProxy)


@pytest.fixture
def proxy_url(proxy: ThreadingHTTPServer) -> str:
    return f"http://127.0.0.1:{proxy.server_address[1]}"


@pytest.fixture
def closed_port() -> int:
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        return probe.getsockname()[1]


@pytest.fixture
def crawl(tmp_path: Path, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch, origin, proxy_url):
    events_url = f"http://127.0.0.1:{origin.server_address[1]}/events.json"

    def run(
        *,
        proxy: str | None = proxy_url,
        out: Path = tmp_path / "out",
        on_event: Callable[[], None] | None = None,
        timeout: str = "30",
        events: list[dict] = FIXTURE_EVENTS,
    ) -> tuple[int, dict, Path]:
        origin.payload = events
        if proxy is None:
            monkeypatch.delenv("PROXY_URL", raising=False)
        else:
            monkeypatch.setenv("PROXY_URL", proxy)
        sources = {"fixture": FixtureSource(events_url, on_event)}
        code = main(["--source", "fixture", "--out", str(out), "--timeout", timeout], sources)
        return code, json.loads(capsys.readouterr().out), out

    return run


class _Pages(BaseHTTPRequestHandler):
    def do_GET(self) -> None:
        self.server.requests.append(self.path)
        parsed = urlsplit(self.path)
        routes = self.server.routes
        if parsed.path == "/robots.txt":
            self._send(200, routes.get("robots", "User-agent: *\nAllow: /\n"), "text/plain")
            return
        if parsed.path == "/search":
            links = "".join(f'<a class="result__a" href="{href}">{href}</a>' for href in self.server.links)
            self._send(self.server.search_status, f"<html><body>{links}</body></html>", "text/html")
            return
        if parsed.path == "/deny":
            self._send(403, "denied", "text/plain")
            return
        if parsed.path == "/slow":
            self.send_response(503)
            self.send_header("Retry-After", "30")
            self.send_header("Content-Length", "4")
            self.end_headers()
            self.wfile.write(b"wait")
            return
        body = routes.get(parsed.path)
        if body is None:
            self._send(404, "missing", "text/plain")
            return
        self._send(200, body, "text/html")

    def _send(self, status: int, body: str, content_type: str) -> None:
        data = body.encode()
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def log_message(self, *args: object) -> None:
        pass


def _serve_pages(links: list[str], routes: dict[str, str]) -> ThreadingHTTPServer:
    server = ThreadingHTTPServer(("127.0.0.1", 0), _Pages)
    server.requests = []
    server.links = links
    server.routes = routes
    server.search_status = 200
    thread = threading.Thread(target=server.serve_forever, kwargs={"poll_interval": 0.05}, daemon=True)
    thread.start()
    return server


@pytest.fixture
def pages():
    servers: list[ThreadingHTTPServer] = []

    def start(links: list[str], routes: dict[str, str]) -> ThreadingHTTPServer:
        server = _serve_pages(links, routes)
        servers.append(server)
        return server

    yield start
    for server in servers:
        server.shutdown()
        server.server_close()
