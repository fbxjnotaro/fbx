from __future__ import annotations

import json
from http.server import ThreadingHTTPServer
from pathlib import Path

import pytest

from fbx_crawler.cli import main
from fbx_crawler.pages import events_from_page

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


def test_search_http_202_is_diagnosed_as_search_blocked(pages, tmp_path, capsys, monkeypatch, proxy_url):
    origin = pages(["/yoga"], {"/yoga": YOGA})
    origin.search_status = 202
    code, report, origin = crawl_web(tmp_path, capsys, monkeypatch, proxy_url, origin)

    assert code != 0
    assert report["phase"] == "failed"
    assert report["error"].startswith("search_blocked:")
    assert "search_status_202" in report["error"]
    assert "no event was accepted" not in report["error"]
    assert "/yoga" not in origin.requests
    assert list((tmp_path / "out").rglob("*.csv")) == []
    assert list((tmp_path / "out").rglob("*.ready")) == []


def test_search_http_200_without_results_is_search_empty(pages, tmp_path, capsys, monkeypatch, proxy_url):
    origin = pages([], {})
    code, report, origin = crawl_web(tmp_path, capsys, monkeypatch, proxy_url, origin)

    assert code != 0
    assert report["phase"] == "failed"
    assert report["error"].startswith("search_empty:")
    assert list((tmp_path / "out").rglob("*.ready")) == []


@pytest.mark.parametrize(
    ("text", "food", "drink", "offer"),
    [
        ("Fest. Gratis Getränk für alle! Musik.", None, True, "Gratis Getränk für alle!"),
        ("Free food and free drinks at noon", True, True, "Free food and free drinks at noon"),
        ("Kein gratis Getränk.", None, None, ""),
        ("Neujahrsapéro im Saal.", None, None, ""),
    ],
)
def test_the_offer_is_the_sentence_that_states_it(text, food, drink, offer):
    [event] = events_from_page("https://example.ch/fest", YOGA.replace("Yoga am See. Gratis Getränk.", text).replace("Gratis Getränk.</p>", "</p>"))
    assert (event.free_food, event.free_drink, event.free_offer) == (food, drink, offer)


def test_an_offer_inside_long_text_without_sentences_is_cut_around_the_phrase():
    page = YOGA.replace("Wellness. Gratis Getränk.", "Menu Kontakt " * 40 + "gratis essen " + "Impressum " * 40).replace(
        "Yoga am See. Gratis Getränk.", "Yoga"
    )
    [event] = events_from_page("https://example.ch/fest", page)
    assert "gratis essen" in event.free_offer
    assert len(event.free_offer) < 180
