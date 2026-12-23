from __future__ import annotations

import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit

import pytest

from fbx_crawler.cli import main

YOGA = """<!doctype html>
<html lang="de"><head><title>Seeyoga</title>
<script type="application/ld+json">
{"@type":"Event","@id":"yoga-1","name":"Seeyoga","description":"Yoga am See. Gratis Getränk.",
 "startDate":"2027-01-16T09:00:00+01:00","endDate":"2027-01-16T10:00:00+01:00",
 "location":{"@type":"Place","name":"Seequai, Rapperswil","geo":{"latitude":47.2267,"longitude":8.8184}},
 "offers":{"@type":"Offer","price":"0","priceCurrency":"CHF"}}
</script></head><body><h1>Seeyoga</h1><p>Wellness. Gratis Getränk.</p></body></html>
"""

CONCERT = """<!doctype html>
<html lang="de"><head><title>Konzert</title>
<script type="application/ld+json">
{"@type":"Event","@id":"concert-1","name":"Abendkonzert","description":"Konzert im Schloss.",
 "startDate":"2027-01-20T19:00:00+01:00","endDate":"2027-01-20T21:00:00+01:00",
 "location":{"@type":"Place","name":"Schloss, Rapperswil","geo":{"latitude":47.2267,"longitude":8.8184}},
 "offers":{"@type":"Offer","price":"25","priceCurrency":"CHF"}}
</script></head><body><h1>Abendkonzert</h1></body></html>
"""

NO_PRICE = """<!doctype html>
<html lang="de"><head><title>Lauf</title>
<script type="application/ld+json">
{"@type":"Event","@id":"run-1","name":"Seelauf","description":"Sportlicher Lauf.",
 "startDate":"2027-02-03T18:30:00+01:00","endDate":"2027-02-03T19:30:00+01:00",
 "location":{"@type":"Place","name":"Pfaeffikon","geo":{"latitude":47.2014,"longitude":8.7787}}}
</script></head><body><h1>Seelauf</h1><p>Sport</p></body></html>
"""

FORBIDDEN = """<!doctype html>
<html lang="de"><head><title>Gesperrt</title></head>
<body><p>Die Vervielfältigung ohne schriftliche Zustimmung ist untersagt.</p>
<a href="/yoga">Yoga</a></body></html>
"""

CAPTCHA = """<!doctype html>
<html><head><title>Captcha</title></head>
<body><div class="g-recaptcha"></div></body></html>
"""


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
            self._send(200, f"<html><body>{links}</body></html>", "text/html")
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


def _serve(links: list[str], routes: dict[str, str]) -> ThreadingHTTPServer:
    server = ThreadingHTTPServer(("127.0.0.1", 0), _Pages)
    server.requests = []
    server.links = links
    server.routes = routes
    thread = threading.Thread(target=server.serve_forever, kwargs={"poll_interval": 0.05}, daemon=True)
    thread.start()
    return server


@pytest.fixture
def pages():
    servers: list[ThreadingHTTPServer] = []

    def start(links: list[str], routes: dict[str, str]) -> ThreadingHTTPServer:
        server = _serve(links, routes)
        servers.append(server)
        return server

    yield start
    for server in servers:
        server.shutdown()
        server.server_close()


def crawl_web(tmp_path: Path, capsys, monkeypatch, proxy_url: str, origin: ThreadingHTTPServer):
    base = f"http://127.0.0.1:{origin.server_address[1]}"
    origin.links = [f"{base}{path}" if path.startswith("/") else path for path in origin.links]
    monkeypatch.setenv("PROXY_URL", proxy_url)
    monkeypatch.setattr("fbx_crawler.web.SEARCH_URL", f"{base}/search")
    code = main(["--out", str(tmp_path / "out"), "--timeout", "30"])
    printed = json.loads(capsys.readouterr().out)
    return code, printed, origin


def test_web_search_keeps_interest_events_and_writes_csv(pages, tmp_path, capsys, monkeypatch, proxy_url):
    origin = pages(
        ["/yoga", "/concert", "/run"],
        {"/yoga": YOGA, "/concert": CONCERT, "/run": NO_PRICE},
    )
    code, report, origin = crawl_web(tmp_path, capsys, monkeypatch, proxy_url, origin)

    assert code == 0
    assert report["phase"] == "published"
    assert report["accepted"] == 1
    rows = Path(report["batch"]).read_text(encoding="utf-8")
    assert "Seeyoga" in rows
    assert "Abendkonzert" not in rows
    assert "Seelauf" not in rows
    reasons = {item["reason"] for item in report["rejected"]}
    assert "outside_interest" in reasons
    assert "unknown_price" in reasons
    assert any(path.startswith("/search?") for path in origin.requests)
    assert "/yoga" in origin.requests
    assert "/robots.txt" in origin.requests


def test_robots_disallow_skips_the_page(pages, tmp_path, capsys, monkeypatch, proxy_url):
    origin = pages(["/yoga"], {"/yoga": YOGA, "robots": "User-agent: *\nDisallow: /yoga\n"})
    code, report, origin = crawl_web(tmp_path, capsys, monkeypatch, proxy_url, origin)

    assert code != 0
    assert "/yoga" not in origin.requests
    assert any(item["reason"] == "robots_disallow" for item in report["rejected"])
    assert list((tmp_path / "out").rglob("*.ready")) == []


def test_terms_that_forbid_republication_skip_the_page(pages, tmp_path, capsys, monkeypatch, proxy_url):
    origin = pages(["/forbidden"], {"/forbidden": FORBIDDEN})
    code, report, origin = crawl_web(tmp_path, capsys, monkeypatch, proxy_url, origin)

    assert code != 0
    assert any(item["reason"] == "terms_forbid" for item in report["rejected"])
    assert "/forbidden" in origin.requests


def test_access_denial_stops_the_host(pages, tmp_path, capsys, monkeypatch, proxy_url):
    origin = pages(["/deny", "/yoga"], {"/yoga": YOGA})
    code, report, origin = crawl_web(tmp_path, capsys, monkeypatch, proxy_url, origin)

    assert "/deny" in origin.requests
    assert "/yoga" not in origin.requests
    assert any(item["reason"] == "host_stopped" for item in report["rejected"])
    assert code != 0


def test_captcha_stops_the_host(pages, tmp_path, capsys, monkeypatch, proxy_url):
    origin = pages(["/captcha", "/yoga"], {"/captcha": CAPTCHA, "/yoga": YOGA})
    _, report, origin = crawl_web(tmp_path, capsys, monkeypatch, proxy_url, origin)

    assert "/captcha" in origin.requests
    assert "/yoga" not in origin.requests
    assert any(item["reason"] == "host_stopped" for item in report["rejected"])


def test_retry_after_stops_the_host(pages, tmp_path, capsys, monkeypatch, proxy_url):
    origin = pages(["/slow", "/yoga"], {"/yoga": YOGA})
    _, report, origin = crawl_web(tmp_path, capsys, monkeypatch, proxy_url, origin)

    assert "/slow" in origin.requests
    assert "/yoga" not in origin.requests
    assert any(item["reason"] == "host_stopped" for item in report["rejected"])
