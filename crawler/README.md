# fbx crawler

The crawler searches public event pages, keeps events of interest, and writes a CSV batch for the fbx importer. It does not connect to the fbx database. See [issue #44](https://github.com/fbxjnotaro/fbx/issues/44).

## What a run does

The default mode is web search. `--source web`, or no `--source`, searches for candidate event pages about Rapperswil in January and February 2027. `--source authorized` keeps the earlier mode: it collects from the one source URL in `AUTHORIZED_SOURCE_URL`. Both modes keep an event only when the page or record states free food, free drink, sport, or wellness. Neither mode invents events or missing fields.

Before it reads a page, the run fetches that host's `robots.txt`. It skips a page whose robots rules or terms forbid collection or republication. Access denial, a CAPTCHA, or `Retry-After` stops that host for the rest of the run. The crawler does not bypass a block.

## Live collection needs PROXY_URL

`PROXY_URL` is an environment variable. The crawler does not read a `.env` file. Set it to a reachable `socks5h://`, `http://`, or `https://` proxy. DNS resolves at the proxy. `socks5://` is refused.

Without a valid `PROXY_URL`, a run exits with code 1, prints a `blocked` report, and writes no `.ready`. Every request goes through the proxy. There is no direct fallback.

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

Authorized-source mode:

```bash
PROXY_URL=socks5h://user:password@proxy.example:1080 AUTHORIZED_SOURCE_URL=https://source.example/events uv run python -m fbx_crawler --source authorized --out /path/to/batches
```

`--timeout` sets the wall-clock limit in seconds. The default is 900.

The run prints a JSON report to stdout. The report has the phase, the batch path, the SHA-256, the accepted count, and each rejected event or skipped page with its reason. The exit code is 0 only when the phase is `published`.

## Batch directory

- `OUT/.lock` holds the run lock. A second run exits as `blocked` while the first one runs.
- `OUT/work/` holds the CSV while the run writes it. The next run deletes anything left there.
- `OUT/incoming/NAME.csv` is the batch in the importer template format: 26 columns, comma delimiter, UTF-8 without BOM.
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

`free_entry`, `free_food`, and `free_drink` are written only when the source states them. Otherwise the cell stays empty. A text cell that starts with `=`, `+`, `-`, or `@`, after any leading whitespace, gets a `'` prefix.

`external_id` is the first 32 hex characters of the SHA-256 of `source_id`. The same source event keeps its `external_id` across runs, so a second import updates it.
