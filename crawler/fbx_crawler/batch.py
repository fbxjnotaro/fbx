from __future__ import annotations

import csv
import fcntl
import hashlib
import os
import secrets
import signal
from collections.abc import Callable, Iterable, Iterator
from contextlib import contextmanager
from dataclasses import dataclass, field
from datetime import UTC, datetime
from enum import StrEnum
from pathlib import Path

import httpx

from fbx_crawler.events import EVENT_COLUMNS, Accepted, Reason, Rejected, SourceEvent, decide
from fbx_crawler.proxy import proxied_client

Source = Callable[[httpx.Client], Iterable[SourceEvent]]

MAX_ROWS = 500


class RunPhase(StrEnum):
    BLOCKED = "blocked"
    COLLECTING = "collecting"
    PUBLISHING = "publishing"
    PUBLISHED = "published"
    FAILED = "failed"


_NEXT: dict[RunPhase, tuple[RunPhase, ...]] = {
    RunPhase.BLOCKED: (RunPhase.COLLECTING,),
    RunPhase.COLLECTING: (RunPhase.PUBLISHING, RunPhase.FAILED),
    RunPhase.PUBLISHING: (RunPhase.PUBLISHED, RunPhase.FAILED),
}


class BatchLocked(Exception):
    pass


class RunTimeout(Exception):
    pass


class BatchRefused(Exception):
    pass


@dataclass
class Report:
    source: str
    phase: RunPhase = RunPhase.BLOCKED
    batch: str | None = None
    sha256: str | None = None
    accepted: int = 0
    rejected: list[dict[str, str]] = field(default_factory=list)
    error: str | None = None

    def advance(self, phase: RunPhase) -> None:
        if phase not in _NEXT.get(self.phase, ()):
            raise RuntimeError(f"cannot move a run from {self.phase} to {phase}")
        self.phase = phase

    def skip(self, url: str, reason: str) -> None:
        self.rejected.append({"source_id": url, "source_url": url, "reason": reason})


def run_batch(name: str, source: Source, out_dir: Path, proxy_url: str | None, timeout: float, report: Report) -> None:
    """Call from the main thread: the timeout uses SIGALRM."""
    incoming, work = out_dir / "incoming", out_dir / "work"
    incoming.mkdir(parents=True, exist_ok=True)
    work.mkdir(exist_ok=True)
    with _lock(out_dir / ".lock"):
        for stale in work.iterdir():
            stale.unlink()
        stem = f"{name}-{datetime.now(UTC):%Y%m%dT%H%M%SZ}-{secrets.token_hex(4)}"
        part, sha_part = work / f"{stem}.csv", work / f"{stem}.sha256"
        csv_path, sha_path = incoming / f"{stem}.csv", incoming / f"{stem}.sha256"
        try:
            with _deadline(timeout), proxied_client(proxy_url) as client:
                report.advance(RunPhase.COLLECTING)
                _write_csv(source(client), part, report)
            report.advance(RunPhase.PUBLISHING)
            with part.open("rb") as handle:
                digest = hashlib.file_digest(handle, "sha256").hexdigest()
            sha_part.write_text(f"{digest}  {csv_path.name}\n", encoding="utf-8")
            os.replace(part, csv_path)
            os.replace(sha_part, sha_path)
        except BaseException:
            for path in (sha_path, csv_path, sha_part, part):
                path.unlink(missing_ok=True)
            if report.phase is not RunPhase.BLOCKED:
                report.advance(RunPhase.FAILED)
            raise
        (incoming / f"{stem}.ready").touch(exist_ok=False)
        report.advance(RunPhase.PUBLISHED)
        report.batch, report.sha256 = str(csv_path), digest


def _write_csv(events: Iterable[SourceEvent], path: Path, report: Report) -> None:
    seen: set[str] = set()
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(EVENT_COLUMNS)
        for event in events:
            decision = decide(event)
            if isinstance(decision, Accepted) and decision.row.external_id in seen:
                decision = Rejected(Reason.DUPLICATE)
            match decision:
                case Accepted(row):
                    if report.accepted == MAX_ROWS:
                        raise BatchRefused(f"more than {MAX_ROWS} accepted events; the importer takes at most {MAX_ROWS}")
                    writer.writerow(row.cells())
                    seen.add(row.external_id)
                    report.accepted += 1
                case Rejected(reason):
                    report.rejected.append(
                        {"source_id": event.source_id, "source_url": event.source_url, "reason": reason}
                    )
        handle.flush()
        os.fsync(handle.fileno())
    if not report.accepted:
        raise BatchRefused("no event was accepted")


@contextmanager
def _lock(path: Path) -> Iterator[None]:
    with path.open("w") as handle:
        try:
            fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            raise BatchLocked(f"another crawler run holds {path}") from None
        yield


@contextmanager
def _deadline(seconds: float) -> Iterator[None]:
    def expire(signum: int, frame: object) -> None:
        raise RunTimeout(f"run exceeded {seconds:g} s")

    previous = signal.signal(signal.SIGALRM, expire)
    signal.setitimer(signal.ITIMER_REAL, seconds)
    try:
        yield
    finally:
        signal.setitimer(signal.ITIMER_REAL, 0)
        signal.signal(signal.SIGALRM, previous)
