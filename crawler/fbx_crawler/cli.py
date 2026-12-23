from __future__ import annotations

import argparse
import json
import os
from collections.abc import Mapping, Sequence
from dataclasses import asdict
from pathlib import Path

from fbx_crawler.batch import Report, RunPhase, Source, run_batch

AUTHORIZED_SOURCES: Mapping[str, Source] = {}


def main(argv: Sequence[str] | None = None, sources: Mapping[str, Source] = AUTHORIZED_SOURCES) -> int:
    parser = argparse.ArgumentParser(
        prog="fbx_crawler", description="Collect events from an authorized source into an importer CSV batch."
    )
    parser.add_argument("--source", required=True, help="name of an authorized source adapter")
    parser.add_argument("--out", required=True, type=Path, help="batch directory; batches land in OUT/incoming")
    parser.add_argument("--timeout", type=float, default=900.0, help="seconds before the run aborts (default 900)")
    args = parser.parse_args(argv)
    if args.timeout <= 0:
        parser.error("--timeout must be positive")

    report = Report(source=args.source)
    source = sources.get(args.source)
    if source is None:
        report.error = f"no authorized source adapter named {args.source!r}; live collection stays blocked"
    else:
        try:
            run_batch(args.source, source, args.out, os.environ.get("PROXY_URL"), args.timeout, report)
        except Exception as exc:
            report.error = f"{type(exc).__name__}: {exc}"
    print(json.dumps(asdict(report), indent=2))
    return 0 if report.phase is RunPhase.PUBLISHED else 1
