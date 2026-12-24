from __future__ import annotations

import csv
import json
from pathlib import Path

import httpx
import pytest
from test_cli import COLUMNS
from test_web import YOGA

from fbx_crawler.cli import main
from fbx_crawler.collect import SourcesFileError, read_sources

FIXTURES = Path(__file__).parent / "fixtures"

FESTIVAL = """<!doctype html>
<html lang="de"><head><title>Seefest</title>
<script type="application/ld+json">
{"@context":"https://schema.org","@graph":[
 {"@type":"BreadcrumbList","name":"Start","itemListElement":[]},
 {"@type":"Festival","@id":"fest-1","name":"Seefest","description":"Fest am See. Gratis Getränk.",
  "startDate":"2027-01-01T17:00:00+01:00","endDate":"2027-01-01T20:00:00+01:00",
  "location":{"@type":"Place","name":"Hauptplatz, Rapperswil","geo":{"latitude":47.2265,"longitude":8.8170}},
  "offers":{"@type":"AggregateOffer","priceCurrency":"CHF",
            "offers":[{"@type":"Offer","price":"12.00"},{"@type":"Offer","price":12}]}}
]}
</script></head><body><h1>Seefest</h1></body></html>
"""

SPORTS_NO_GEO = """<!doctype html>
<html lang="de"><head><title>Ultra</title>
<script type="application/ld+json">
{"@type":"SportsEvent","@id":"ultra-1","name":"Community Ultra Run","description":"Lauf um den See.",
 "startDate":"2027-01-23T08:00:00+01:00","endDate":"2027-01-23T16:00:00+01:00",
 "location":{"@type":"Place","name":"Pfaeffikersee"},
 "offers":{"@type":"Offer","price":0,"priceCurrency":"CHF"}}
</script></head><body><h1>Ultra</h1></body></html>
"""

MIXED_PRICES = """<!doctype html>
<html lang="de"><head><title>Workshop</title>
<script type="application/ld+json">
{"@type":"Event","@id":"workshop-1","name":"Yoga Workshop","description":"Yoga und Pilates.",
 "startDate":"2027-01-10T10:00:00+01:00","endDate":"2027-01-10T12:00:00+01:00",
 "location":{"@type":"Place","name":"Lachen","geo":{"latitude":47.1919,"longitude":8.8541}},
 "offers":{"@type":"AggregateOffer","priceCurrency":"CHF",
           "offers":[{"@type":"Offer","price":"20"},{"@type":"Offer","price":"35"}]}}
</script></head><body><h1>Yoga Workshop</h1></body></html>
"""

UNREADABLE = """<!doctype html>
<html lang="de"><head><title>Aktuelles</title>
<script>var lat = 47.2301; var lng = 8.8200; var price = 15;</script>
<script type="application/ld+json">{"@type":"Event", broken</script>
</head><body><div class="h-event"><h1 class="p-name">Yoga am See</h1>
<time class="dt-start" datetime="2027-01-16T09:00">16.01.2027</time></div></body></html>
"""

ROUTES = {
    "/yoga": YOGA,
    "/festival": FESTIVAL,
    "/ultra": SPORTS_NO_GEO,
    "/workshop": MIXED_PRICES,
    "/aktuelles": UNREADABLE,
}


def crawl_sources(tmp_path: Path, capsys, monkeypatch, proxy_url: str, lines: list[str], out: Path | None = None):
    sources = tmp_path / "sources.txt"
    sources.write_text("\n".join(lines) + "\n", encoding="utf-8")
    out = out or tmp_path / "out"
    monkeypatch.setenv("PROXY_URL", proxy_url)
    code = main(["--sources-file", str(sources), "--out", str(out), "--timeout", "30"])
    return code, json.loads(capsys.readouterr().out), out


def site(pages) -> tuple[object, list[str]]:
    origin = pages([], ROUTES)
    base = f"http://127.0.0.1:{origin.server_address[1]}"
    lines = ["# prepared pages", "", *(f"{base}{path}" for path in [*ROUTES, "/gone"])]
    return origin, lines


def rows(report: dict) -> dict[str, dict[str, str]]:
    with open(report["batch"], encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle)
        assert reader.fieldnames == COLUMNS
        return {row["title"]: row for row in reader}


def reasons(report: dict) -> dict[str, str]:
    return {item["source_url"].rsplit("/", 1)[-1]: item["reason"] for item in report["rejected"]}


def test_sources_file_writes_the_batch_without_searching(pages, tmp_path, capsys, monkeypatch, proxy_url):
    origin, lines = site(pages)
    code, report, out = crawl_sources(tmp_path, capsys, monkeypatch, proxy_url, lines)

    assert code == 0
    assert report["source"] == "sources-file"
    assert report["phase"] == "published"
    assert not any(path.startswith("/search") for path in origin.requests)
    written = rows(report)
    assert set(written) == {"Seeyoga", "Seefest"}
    assert written["Seefest"]["price_cents"] == "1200"
    assert written["Seefest"]["currency"] == "CHF"
    assert (written["Seefest"]["latitude"], written["Seefest"]["longitude"]) == ("47.2265", "8.817")
    stem = Path(report["batch"]).stem
    assert sorted(p.name for p in (out / "incoming").iterdir()) == [f"{stem}.csv", f"{stem}.ready", f"{stem}.sha256"]


def test_sources_file_ids_are_stable_across_runs(pages, tmp_path, capsys, monkeypatch, proxy_url):
    _, lines = site(pages)
    _, first, out = crawl_sources(tmp_path, capsys, monkeypatch, proxy_url, lines)
    _, second, _ = crawl_sources(tmp_path, capsys, monkeypatch, proxy_url, lines, out=out)

    assert first["batch"] != second["batch"]
    first_ids = {title: row["external_id"] for title, row in rows(first).items()}
    assert first_ids == {title: row["external_id"] for title, row in rows(second).items()}
    assert len(set(first_ids.values())) == 2


def test_unreadable_page_records_a_reason_and_invents_nothing(pages, tmp_path, capsys, monkeypatch, proxy_url):
    _, lines = site(pages)
    _, report, _ = crawl_sources(tmp_path, capsys, monkeypatch, proxy_url, lines)

    assert reasons(report)["aktuelles"] == "no_event_data"
    assert reasons(report)["gone"] == "page_status_404"
    assert "Yoga am See" not in rows(report)
    batch = Path(report["batch"]).read_text(encoding="utf-8")
    assert "47.2301" not in batch
    assert "aktuelles" not in batch


def test_missing_required_fields_keep_the_decide_reason(pages, tmp_path, capsys, monkeypatch, proxy_url):
    _, lines = site(pages)
    _, report, _ = crawl_sources(tmp_path, capsys, monkeypatch, proxy_url, lines)

    assert reasons(report)["ultra"] == "missing_coordinates"
    assert reasons(report)["workshop"] == "unknown_price"


@pytest.mark.parametrize(
    "line",
    ["ftp://example.invalid/event", "www.example.invalid/event", "https://", "https://exa mple.invalid/e"],
)
def test_invalid_sources_file_line_fails_closed(tmp_path, capsys, monkeypatch, proxy, proxy_url, line):
    code, report, out = crawl_sources(tmp_path, capsys, monkeypatch, proxy_url, ["https://ok.invalid/a", line])

    assert code != 0
    assert report["phase"] == "blocked"
    assert "line 2" in report["error"]
    assert not out.exists()
    assert proxy.forwarded == 0


def test_missing_sources_file_fails_closed(tmp_path, capsys, monkeypatch, proxy_url):
    monkeypatch.setenv("PROXY_URL", proxy_url)
    code = main(["--sources-file", str(tmp_path / "absent.txt"), "--out", str(tmp_path / "out")])
    report = json.loads(capsys.readouterr().out)

    assert code != 0
    assert report["phase"] == "blocked"
    assert "--sources-file" in report["error"]
    assert not (tmp_path / "out").exists()


def test_prepared_source_urls_parse():
    urls = read_sources(FIXTURES / "prepared-source-urls.txt")

    assert len(urls) == 6
    assert all(url.startswith("https://") for url in urls)


def test_empty_sources_file_is_refused(tmp_path):
    empty = tmp_path / "empty.txt"
    empty.write_text("# nothing yet\n\n", encoding="utf-8")

    with pytest.raises(SourcesFileError):
        read_sources(empty)


def test_proxy_password_never_reaches_the_report(proxy, tmp_path, capsys, monkeypatch):
    proxy_url = f"http://fbx:s3cr%40t-pw@127.0.0.1:{proxy.server_address[1]}"
    monkeypatch.setenv("PROXY_URL", proxy_url)

    def leaky(client: httpx.Client):
        raise httpx.ProxyError(f"cannot tunnel via {proxy_url} (password s3cr@t-pw)")
        yield

    code = main(["--source", "leaky", "--out", str(tmp_path / "out"), "--timeout", "30"], {"leaky": leaky})
    printed = capsys.readouterr().out
    report = json.loads(printed)

    assert code != 0
    assert report["error"].startswith("ProxyError: cannot tunnel via http://***@127.0.0.1:")
    for secret in ("s3cr", "fbx:"):
        assert secret not in printed
