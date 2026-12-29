from __future__ import annotations

import csv
import hashlib
import json
import os
import re
import socket
import subprocess
import sys
import time
from pathlib import Path

import pytest
from conftest import FIXTURE_EVENTS
from fbx_crawler.cli import main

COLUMNS = [
    "external_id",
    "source_locale",
    "title",
    "description",
    "location",
    "latitude",
    "longitude",
    "from_datetime",
    "to_datetime",
    "timezone",
    "is_all_day",
    "price_cents",
    "currency",
    "member_limit",
    "is_public",
    "kind",
    "tags",
    "free_entry",
    "free_food",
    "free_drink",
    "free_offer",
    "source_name",
    "source_url",
    "organizer_email",
    "commission_bps",
    "recurrence_rule",
    "active",
]
TEXT_COLUMNS = ["title", "description", "location", "tags", "free_offer", "source_name", "source_url", "organizer_email", "recurrence_rule"]
ACCEPTED_URLS = {"https://fixture.invalid/yoga", "https://fixture.invalid/run", "https://fixture.invalid/inject"}


def rows_by_url(report: dict) -> dict[str, dict[str, str]]:
    with open(report["batch"], encoding="utf-8", newline="") as handle:
        return {row["source_url"]: row for row in csv.DictReader(handle)}


def reasons(report: dict) -> dict[str, str]:
    return {item["source_id"]: item["reason"] for item in report["rejected"]}


def files(directory: Path) -> list[str]:
    return sorted(path.name for path in directory.rglob("*") if path.is_file() and path.name != ".lock")


@pytest.mark.parametrize(
    "bad_proxy_url",
    [None, "", "not a url", "socks5://127.0.0.1:{port}", "ftp://127.0.0.1:{port}", "http://127.0.0.1", "http://:{port}"],
)
def test_missing_or_invalid_proxy_url_fails_closed(crawl, origin, proxy, bad_proxy_url):
    listening = bad_proxy_url and bad_proxy_url.format(port=proxy.server_address[1])
    code, report, out = crawl(proxy=listening)

    assert code != 0
    assert report["phase"] == "blocked"
    assert origin.requests == []
    assert files(out) == []


def test_unreachable_proxy_fails_closed(crawl, origin, closed_port):
    code, report, out = crawl(proxy=f"http://127.0.0.1:{closed_port}")

    assert code != 0
    assert report["phase"] == "blocked"
    assert origin.requests == []
    assert files(out) == []


def test_fixture_run_publishes_csv_checksum_and_ready_through_the_proxy(crawl, origin):
    code, report, out = crawl()

    assert code == 0
    assert report["phase"] == "published"
    csv_path = Path(report["batch"])
    stem = csv_path.stem
    assert files(out) == sorted([f"{stem}.csv", f"{stem}.ready", f"{stem}.sha256"])
    assert csv_path.parent == out / "incoming"
    raw = csv_path.read_bytes()
    assert raw.startswith((",".join(COLUMNS) + "\r\n").encode())
    assert set(rows_by_url(report)) == ACCEPTED_URLS
    assert len(raw.decode("utf-8").splitlines()) == 1 + len(ACCEPTED_URLS)
    digest = hashlib.sha256(raw).hexdigest()
    assert (out / "incoming" / f"{stem}.sha256").read_text() == f"{digest}  {csv_path.name}\n"
    assert report["sha256"] == digest
    assert origin.requests
    assert all(request.get("via") == "1.1 test-proxy" for request in origin.requests)
    user_agent = origin.requests[0]["user-agent"]
    assert "@" not in user_agent
    assert "contabo" not in user_agent.lower()
    assert socket.gethostname() not in user_agent
    assert not re.search(r"\d+\.\d+\.\d+\.\d+", user_agent)


def test_missing_required_field_is_rejected_and_valid_rows_still_write(crawl):
    code, report, _ = crawl()

    assert code == 0
    assert reasons(report)["fixture-no-title"] == "missing_title"
    assert reasons(report)["fixture-no-end"] == "missing_to_datetime"
    assert reasons(report)["fixture-no-coordinates"] == "missing_coordinates"
    assert set(rows_by_url(report)) == ACCEPTED_URLS
    assert report["accepted"] == len(ACCEPTED_URLS)


def test_unknown_price_is_rejected(crawl):
    _, report, _ = crawl()

    assert reasons(report)["fixture-price-unknown"] == "unknown_price"
    assert "https://fixture.invalid/price-unknown" not in rows_by_url(report)


def test_events_outside_the_window_or_radius_are_rejected(crawl):
    _, report, _ = crawl()

    assert reasons(report)["fixture-march"] == "outside_window"
    assert reasons(report)["fixture-bern"] == "outside_radius"


def test_benefits_stay_unset_unless_the_source_confirms_them(crawl):
    _, report, _ = crawl()
    rows = rows_by_url(report)

    def benefits(url: str) -> tuple[str, str, str]:
        row = rows[url]
        return row["free_entry"], row["free_food"], row["free_drink"]

    assert benefits("https://fixture.invalid/yoga") == ("1", "", "1")
    assert benefits("https://fixture.invalid/run") == ("0", "0", "1")
    assert benefits("https://fixture.invalid/inject") == ("", "", "")


def test_formula_prefixes_are_neutralized_past_the_importer_trim(crawl):
    _, report, _ = crawl()
    rows = rows_by_url(report)

    injected = rows["https://fixture.invalid/inject"]
    assert injected["title"] == '\'=HYPERLINK("https://fixture.invalid")'
    assert injected["description"] == "'+41 55 000 00 00"
    assert injected["location"] == "'  -Seedamm"
    assert injected["tags"] == "'@here"
    for row in rows.values():
        for column in TEXT_COLUMNS:
            assert not row[column].strip().startswith(("=", "+", "-", "@"))


def test_overlapping_run_is_refused_by_the_lock(crawl):
    overlapping = []

    def start_second_run() -> None:
        if not overlapping:
            overlapping.append(crawl())

    code, _, out = crawl(on_event=start_second_run)

    second_code, second_report, _ = overlapping[0]
    assert second_code != 0
    assert second_report["phase"] == "blocked"
    assert code == 0
    assert len(list((out / "incoming").glob("*.ready"))) == 1


def test_external_id_is_stable_across_runs(crawl):
    _, first, out = crawl()
    _, second, _ = crawl(out=out)

    first_ids = {url: row["external_id"] for url, row in rows_by_url(first).items()}
    second_ids = {url: row["external_id"] for url, row in rows_by_url(second).items()}
    assert first["batch"] != second["batch"]
    assert first_ids == second_ids
    assert len(set(first_ids.values())) == len(ACCEPTED_URLS)
    assert all(re.fullmatch(r"[A-Za-z0-9_-]{1,64}", value) for value in first_ids.values())


def test_repeated_source_event_is_written_once(crawl):
    yoga = FIXTURE_EVENTS[0]
    code, report, _ = crawl(events=[yoga, yoga])

    assert code == 0
    assert report["accepted"] == 1
    assert reasons(report) == {"fixture-yoga": "duplicate"}
    assert set(rows_by_url(report)) == {yoga["source_url"]}


@pytest.mark.parametrize("accepted", [0, 501])
def test_run_outside_the_importer_row_range_publishes_nothing(crawl, accepted):
    events = [
        {**FIXTURE_EVENTS[0], "source_id": f"fixture-{n}", "source_url": f"https://fixture.invalid/{n}"}
        for n in range(accepted)
    ]
    code, report, out = crawl(events=events + [FIXTURE_EVENTS[-1]])

    assert code != 0
    assert report["phase"] == "failed"
    assert files(out) == []


def test_timed_out_run_leaves_no_ready_and_no_batch(crawl):
    code, report, out = crawl(on_event=lambda: time.sleep(5), timeout="0.3")

    assert code != 0
    assert report["phase"] == "failed"
    assert files(out) == []


def test_event_outside_the_interest_rules_is_rejected(crawl):
    concert = {
        **FIXTURE_EVENTS[0],
        "source_id": "fixture-concert",
        "source_url": "https://fixture.invalid/concert",
        "title": "Evening concert",
        "kind": "community",
        "free_entry": True,
        "free_food": None,
        "free_drink": None,
    }
    code, report, _ = crawl(events=[*FIXTURE_EVENTS, concert])

    assert code == 0
    assert reasons(report)["fixture-concert"] == "outside_interest"
    assert "https://fixture.invalid/concert" not in rows_by_url(report)


def test_shipped_cli_refuses_collection_without_an_authorized_source(tmp_path, proxy, proxy_url):
    out = tmp_path / "out"
    result = subprocess.run(
        [sys.executable, "-m", "fbx_crawler", "--source", "fixture", "--out", str(out)],
        env={**os.environ, "PROXY_URL": proxy_url},
        capture_output=True,
        text=True,
        timeout=30,
        check=False,
    )

    assert result.returncode != 0
    assert json.loads(result.stdout)["phase"] == "blocked"
    assert not out.exists()
    assert proxy.forwarded == 0


def test_shipped_web_cli_fails_closed_without_proxy_url(tmp_path):
    out = tmp_path / "out"
    env = {key: value for key, value in os.environ.items() if key != "PROXY_URL"}
    result = subprocess.run(
        [sys.executable, "-m", "fbx_crawler", "--out", str(out)],
        env=env,
        capture_output=True,
        text=True,
        timeout=30,
        check=False,
    )

    report = json.loads(result.stdout)
    assert result.returncode != 0
    assert report["phase"] == "blocked"
    assert "PROXY_URL" in report["error"]
    assert list(out.rglob("*.ready")) == []
    assert list(out.rglob("*.csv")) == []


def test_authorized_mode_collects_the_chosen_source(origin, proxy_url, tmp_path, capsys, monkeypatch):
    url = f"http://127.0.0.1:{origin.server_address[1]}/events.json"
    origin.payload = FIXTURE_EVENTS
    monkeypatch.setenv("PROXY_URL", proxy_url)
    monkeypatch.setenv("AUTHORIZED_SOURCE_URL", url)

    code = main(["--source", "authorized", "--out", str(tmp_path / "out"), "--timeout", "30"])
    report = json.loads(capsys.readouterr().out)

    assert code == 0
    assert report["phase"] == "published"
    assert report["accepted"] == 3
    assert origin.requests
    assert all(request.get("via") == "1.1 test-proxy" for request in origin.requests)


def test_shipped_authorized_cli_fails_closed_without_a_chosen_source(tmp_path, proxy_url):
    out = tmp_path / "out"
    env = {key: value for key, value in os.environ.items() if key != "AUTHORIZED_SOURCE_URL"}
    env["PROXY_URL"] = proxy_url
    result = subprocess.run(
        [sys.executable, "-m", "fbx_crawler", "--source", "authorized", "--out", str(out)],
        env=env,
        capture_output=True,
        text=True,
        timeout=30,
        check=False,
    )

    report = json.loads(result.stdout)
    assert result.returncode != 0
    assert report["phase"] == "blocked"
    assert "AUTHORIZED_SOURCE_URL" in report["error"]
    assert not out.exists()
