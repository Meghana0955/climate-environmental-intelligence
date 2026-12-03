"""
In-memory sliding-window rate limiter.

State lives in the process, so it is exact for a single instance (our free-tier
deployment) but not shared across several. For multiple instances, swap the
store for Redis; the interface below would not change.
"""

import threading
import time
from collections import deque
from typing import Deque, Dict, Optional

from fastapi import HTTPException, Request, status

from app.core.config import get_settings

_MAX_KEYS = 10_000  # bound memory if someone sprays many distinct keys


class SlidingWindowLimiter:
    def __init__(self) -> None:
        self._hits: Dict[str, Deque[float]] = {}
        self._lock = threading.Lock()

    def reset(self) -> None:
        with self._lock:
            self._hits.clear()

    def check(self, key: str, limit: int, window_seconds: int) -> Optional[int]:
        """Record a hit. Returns None if allowed, else seconds until the next slot frees up."""
        now = time.monotonic()
        with self._lock:
            if len(self._hits) > _MAX_KEYS:
                self._hits = {k: q for k, q in self._hits.items() if q and now - q[-1] < window_seconds}
            hits = self._hits.setdefault(key, deque())
            while hits and now - hits[0] >= window_seconds:
                hits.popleft()
            if len(hits) >= limit:
                return max(1, int(window_seconds - (now - hits[0])) + 1)
            hits.append(now)
            return None


limiter = SlidingWindowLimiter()


def client_ip(request: Request) -> str:
    """The caller's IP. X-Forwarded-For is only trusted when proxy hops are configured."""
    hops = get_settings().trusted_proxy_hops
    forwarded = request.headers.get("x-forwarded-for")
    if hops > 0 and forwarded:
        parts = [p.strip() for p in forwarded.split(",") if p.strip()]
        if len(parts) >= hops:
            return parts[-hops]
    return request.client.host if request.client else "unknown"


def enforce(key: str, limit: int, window_seconds: int) -> None:
    """Raise HTTP 429 (with Retry-After) when `key` has exceeded its allowance."""
    if not get_settings().rate_limit_enabled:
        return
    retry_after = limiter.check(key, limit, window_seconds)
    if retry_after is not None:
        raise HTTPException(
            status.HTTP_429_TOO_MANY_REQUESTS,
            f"Too many requests. Please try again in {retry_after} seconds.",
            headers={"Retry-After": str(retry_after)},
        )
