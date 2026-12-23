# fbx crawler

The crawler collects events from an authorized source and writes a CSV batch for the fbx importer. It does not connect to the fbx database. See [issue #44](https://github.com/fbxjnotaro/fbx/issues/44).

## Live collection is blocked

The CLI collects only when both of these exist:

- An authorized source adapter in `AUTHORIZED_SOURCES` in `fbx_crawler/cli.py`. The repository ships none.
- `PROXY_URL` set to a reachable `socks5h://`, `http://`, or `https://` proxy. DNS resolves at the proxy. `socks5://` is refused.

Without both, a run exits with code 1, prints a `blocked` report, and writes no `.ready`. Every request goes through the proxy. There is no direct fallback.

## Run the tests

```bash
cd crawler
uv sync --group dev
uv run pytest -q
```

The tests serve a fixture source on 127.0.0.1 and fetch it through a local proxy. Fixture rows link to `fixture.invalid` and are not real events.

## Run a batch

```bash
cd crawler
PROXY_URL=socks5h://user:password@proxy.example:1080 uv run python -m fbx_crawler --source NAME --out /path/to/batches
```

`--timeout` sets the wall-clock limit in seconds. The default is 900.

The run prints a JSON report to stdout. The report has the phase, the batch path, the SHA-256, the accepted count, and each rejected event with its reason. The exit code is 0 only when the phase is `published`.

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
- No earlier event in the run has the same `external_id`.

A run fails without a `.ready` when it accepts no event, or more than 500, the importer limit.

`free_entry`, `free_food`, and `free_drink` are written only when the source states them. Otherwise the cell stays empty. A text cell that starts with `=`, `+`, `-`, or `@`, after any leading whitespace, gets a `'` prefix.

`external_id` is the first 32 hex characters of the SHA-256 of `source_id`. The same source event keeps its `external_id` across runs, so a second import updates it.

## Add a source adapter

An adapter is a function that takes an `httpx.Client` and yields `SourceEvent` values. Send every request through that client, because it is the only one bound to `PROXY_URL`. Stop when the source refuses access or shows a CAPTCHA. Prefix `source_id` with the adapter name, so that two sources cannot share an `external_id`.

Register the adapter in `AUTHORIZED_SOURCES` only after the source confirms that fbx may republish its events.
