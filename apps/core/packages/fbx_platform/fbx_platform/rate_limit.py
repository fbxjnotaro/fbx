"""In-memory sliding-window rate limiting (Phase 1). Use Redis at scale."""

from __future__ import annotations

import time
from collections import defaultdict
from threading import Lock


class SlidingWindowLimiter:
    def __init__(self) -> None:
        self._hits: dict[str, list[float]] = defaultdict(list)
        self._lock = Lock()

    def allow(self, key: str, max_requests: int, window_seconds: int) -> bool:
        now = time.time()
        with self._lock:
            bucket = self._hits[key]
            cutoff = now - window_seconds
            self._hits[key] = [t for t in bucket if t > cutoff]
            if len(self._hits[key]) >= max_requests:
                return False
            self._hits[key].append(now)
            return True


_limiter = SlidingWindowLimiter()


def check_rate_limit(key: str, max_requests: int, window_seconds: int = 60) -> bool:
    return _limiter.allow(key, max_requests, window_seconds)
