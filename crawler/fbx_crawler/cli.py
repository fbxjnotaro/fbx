from __future__ import annotations

import argparse
import json
import os
from collections.abc import Mapping, Sequence
from dataclasses import asdict
from pathlib import Path
from typing import Any

from fbx_crawler.authorized import AuthorizedCollector
from fbx_crawler.batch import Report, RunPhase, Source, run_batch
from fbx_crawler.collect import SourcesFileCollector, SourcesFileError, read_sources
from fbx_crawler.proxy import redact
from fbx_crawler.web import DiscoveryFailed, WebCollector

AUTHORIZED_SOURCES: Mapping[str, Source] = {}
SOURCES_FILE = "sources-file"


def main(argv: Sequence[str] | None = None, sources: Mapping[str, Source] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="fbx_crawler",
        description="Search public event pages, collect listed event URLs, or collect from one authorized source,"
        " and write an importer CSV batch.",
    )
    parser.add_argument(
        "--source",
        default="web",
        help="web (default) searches public pages; authorized reads AUTHORIZED_SOURCE_URL",
    )
    parser.add_argument(
        "--sources-file",
        type=Path,
        help="file with one http(s) event URL per line; collects those pages instead of searching",
    )
    parser.add_argument("--out", required=True, type=Path, help="batch directory; batches land in OUT/incoming")
    parser.add_argument("--timeout", type=float, default=900.0, help="seconds before the run aborts (default 900)")
    args = parser.parse_args(argv)
    if args.timeout <= 0:
        parser.error("--timeout must be positive")

    proxy_url = os.environ.get("PROXY_URL")
    name = SOURCES_FILE if args.sources_file else args.source
    report = Report(source=name)
    source = _pick(args, report, sources)
    if source is not None:
        try:
            run_batch(name, source, args.out, proxy_url, args.timeout, report)
        except DiscoveryFailed as exc:
            report.error = str(exc)
        except Exception as exc:
            report.error = f"{type(exc).__name__}: {exc}"
    print(json.dumps(_redacted(asdict(report), proxy_url), indent=2))
    return 0 if report.phase is RunPhase.PUBLISHED else 1


def _pick(args: argparse.Namespace, report: Report, sources: Mapping[str, Source] | None) -> Source | None:
    if args.sources_file:
        if args.source != "web":
            report.error = f"--sources-file replaces search; it cannot be combined with --source {args.source}"
            return None
        try:
            return SourcesFileCollector(report, read_sources(args.sources_file))
        except SourcesFileError as exc:
            report.error = str(exc)
            return None
    registry = sources if sources is not None else _shipped(report)
    source = registry.get(args.source)
    if source is None:
        report.error = f"no source named {args.source!r}; live collection stays blocked"
    elif args.source == "authorized" and sources is None and not os.environ.get("AUTHORIZED_SOURCE_URL"):
        report.error = "AUTHORIZED_SOURCE_URL is not set"
        return None
    return source


def _redacted(value: Any, proxy_url: str | None) -> Any:
    if isinstance(value, str):
        return redact(value, proxy_url)
    if isinstance(value, dict):
        return {key: _redacted(item, proxy_url) for key, item in value.items()}
    if isinstance(value, list):
        return [_redacted(item, proxy_url) for item in value]
    return value


def _shipped(report: Report) -> dict[str, Source]:
    return {
        "web": WebCollector(report),
        "authorized": AuthorizedCollector(report, os.environ.get("AUTHORIZED_SOURCE_URL")),
        **AUTHORIZED_SOURCES,
    }
