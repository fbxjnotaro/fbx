# fbx crawler

The crawler reads public event pages, keeps events of interest, and writes a CSV batch for the fbx importer. It does not connect to the fbx database. See [issue #44](https://github.com/fbxjnotaro/fbx/issues/44).

## What a run does

A run finds event pages in one of three ways:

- `--sources-file PATH` collects the event pages listed in a file and does not search. Use it for a live batch.
- `--source web`, or no `--source`, searches DuckDuckGo HTML for candidate event pages about Rapperswil in January and February 2027.
- `--source authorized` collects from the one source URL in `AUTHORIZED_SOURCE_URL`.

All three read each page the same way and keep an event only when the page or record states free food, free drink, sport, or wellness. None of them invents events or missing fields.

Before it reads a page, the run fetches that host's `robots.txt`. It skips a page whose robots rules or terms forbid collection or republication. Access denial, a CAPTCHA, or `Retry-After` stops that host for the rest of the run. The crawler does not bypass a block.

A page yields events from a JSON response in the authorized-source format, or from schema.org JSON-LD whose `@type` is `Event` or an `Event` subtype such as `Festival` or `SportsEvent`, including nodes inside `@graph`. Pages without that data, such as `h-event` microformats or plain HTML, are skipped as `no_event_data`. The price comes from `offers.price`. For an `AggregateOffer`, the price is known only when every nested `offers[].price` is the same number. Otherwise it stays unknown.

## Sources file

```text
# One http(s) URL per line. Blank lines and lines starting with # are skipped.
https://www.example.ch/events/seefest-2027
```

A line that is not an `http://` or `https://` URL, an unreadable file, or a file without URLs stops the run before any request. The report is `blocked` with the line number in `error`, and no batch is written. `--sources-file` cannot be combined with `--source authorized`. `tests/fixtures/prepared-source-urls.txt` lists the prepared live pages.

## Search outcomes

DuckDuckGo HTML is not a reliable live search. From a server it often answers HTTP 202 with no results. The web mode reports why discovery failed instead of an empty batch:

- `search_blocked`: a search request got an unexpected response, such as a non-200 status, a stopped host, a robots failure, or a failed fetch. `error` names the status or reason, the run stops, and nothing is published.
- `search_empty`: every search answered HTTP 200 without result links. Nothing is published.
- Pages found, events rejected: `rejected` lists each page or event with its reason, for example `unknown_price`, `missing_coordinates`, `missing_to_datetime`, `terms_forbid`, or `no_event_data`.

Automatic discovery stays limited to this search for now. A later search API or an authorized feed can replace DuckDuckGo HTML.

## Live collection needs PROXY_URL

`PROXY_URL` is an environment variable. The crawler does not read a `.env` file. Set it to a reachable `socks5h://`, `http://`, or `https://` proxy. DNS resolves at the proxy. `socks5://` is refused.

Without a valid `PROXY_URL`, a run exits with code 1, prints a `blocked` report, and writes no `.ready`. Every request goes through the proxy. There is no direct fallback.

The printed report never shows proxy credentials. URL userinfo (`user:password@`) in any report field, including `error` and text copied from an exception, becomes `***@`, and the `PROXY_URL` password is replaced with `***` wherever it appears.

## Run the tests

```bash
cd crawler
uv sync --group dev
uv run pytest -q
```

The tests serve fixture pages on 127.0.0.1 and fetch them through a local proxy. Fixture rows link to local test hosts and are not real events.

## Run a batch

```bash
cd crawler
PROXY_URL=socks5h://user:password@proxy.example:1080 uv run python -m fbx_crawler --out /path/to/batches
```

Listed event pages:

```bash
PROXY_URL=socks5h://user:password@proxy.example:1080 uv run python -m fbx_crawler --sources-file sources.txt --out /path/to/batches
```

Authorized-source mode:

```bash
PROXY_URL=socks5h://user:password@proxy.example:1080 AUTHORIZED_SOURCE_URL=https://source.example/events uv run python -m fbx_crawler --source authorized --out /path/to/batches
```

`--timeout` sets the wall-clock limit in seconds. The default is 900.

The run prints a JSON report to stdout. The report has the phase, the batch path, the SHA-256, the accepted count, and each rejected event or skipped page with its reason. The exit code is 0 only when the phase is `published`.

## Batch directory

- `OUT/.lock` holds the run lock. A second run exits as `blocked` while the first one runs.
- `OUT/work/` holds the CSV while the run writes it. The next run deletes anything left there.
- `OUT/incoming/NAME.csv` is the batch in the importer template format: 27 columns, comma delimiter, UTF-8 without BOM.
- `OUT/incoming/NAME.sha256` holds the checksum in `sha256sum -c` format.
- `OUT/incoming/NAME.ready` appears last, after the CSV and the checksum. An interrupted or timed-out run leaves no `.ready`.

The importer does not read `incoming/` yet. Until it does, upload the CSV to `POST /v1/events/bulk`.

## Accepted rows

The report lists every event that breaks one of these rules, with a reason:

- `title`, `from_datetime`, `to_datetime`, `price_cents`, `latitude`, and `longitude` are known. The crawler never fills them in.
- The event starts in January or February 2027, in its local time.
- The event location is within 30 km of Rapperswil in a straight line.
- The page states free food, free drink, sport, or wellness.
- No earlier event in the run has the same `external_id`.

A run fails without a `.ready` when it accepts no event, or more than 500, the importer limit.

`free_entry`, `free_food`, and `free_drink` are written only when the source states them. Otherwise the cell stays empty. `free_offer` holds the sentence that states the free food or drink. The importer refuses a `free_food` or `free_drink` row without it, so an authorized source must send `free_offer` too. A text cell that starts with `=`, `+`, `-`, or `@`, after any leading whitespace, gets a `'` prefix.

`external_id` is the first 32 hex characters of the SHA-256 of `source_id`. The same source event keeps its `external_id` across runs, so a second import updates it.
