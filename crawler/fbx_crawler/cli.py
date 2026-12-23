from __future__ import annotations

import argparse
import json
import os
from collections.abc import Mapping, Sequence
from dataclasses import asdict
from pathlib import Path

from fbx_crawler.authorized import AuthorizedCollector
from fbx_crawler.batch import Report, RunPhase, Source, run_batch
from fbx_crawler.web import WebCollector

AUTHORIZED_SOURCES: Mapping[str, Source] = {}


def main(argv: Sequence[str] | None = None, sources: Mapping[str, Source] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="fbx_crawler",
        description="Search public event pages, or collect from one authorized source, and write an importer CSV batch.",
    )
    parser.add_argument(
        "--source",
        default="web",
        help="web (default) searches public pages; authorized reads AUTHORIZED_SOURCE_URL",
    )
    parser.add_argument("--out", required=True, type=Path, help="batch directory; batches land in OUT/incoming")
    parser.add_argument("--timeout", type=float, default=900.0, help="seconds before the run aborts (default 900)")
    args = parser.parse_args(argv)
    if args.timeout <= 0:
        parser.error("--timeout must be positive")

    report = Report(source=args.source)
    registry = sources if sources is not None else _shipped(report)
    source = registry.get(args.source)
    if source is None:
        report.error = f"no source named {args.source!r}; live collection stays blocked"
    elif args.source == "authorized" and sources is None and not os.environ.get("AUTHORIZED_SOURCE_URL"):
        report.error = "AUTHORIZED_SOURCE_URL is not set"
    else:
        try:
            run_batch(args.source, source, args.out, os.environ.get("PROXY_URL"), args.timeout, report)
        except Exception as exc:
            report.error = f"{type(exc).__name__}: {exc}"
    print(json.dumps(asdict(report), indent=2))
    return 0 if report.phase is RunPhase.PUBLISHED else 1


def _shipped(report: Report) -> dict[str, Source]:
    return {
        "web": WebCollector(report),
        "authorized": AuthorizedCollector(report, os.environ.get("AUTHORIZED_SOURCE_URL")),
        **AUTHORIZED_SOURCES,
    }
