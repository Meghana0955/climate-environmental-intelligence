"""
Small in-memory TTL cache for upstream (Open-Meteo) calls.

Why: free cloud hosts share outbound IP addresses, so Open-Meteo can answer "429 too many requests"
even for a handful of calls. Caching cuts the number of calls, coordinates are rounded so nearby
requests share an entry (and nobody's exact location is sent upstream), and when a refresh fails the
last good value is served for a while instead of an error. Per process, like the rate limiter.
"""

import functools
import threading
import time
from typing import Any, Callable, Dict, Tuple

_MAX_ITEMS = 2000
_NEGATIVE_SECONDS = 15  # remember a failure briefly so a burst does not hammer a blocked upstream

_store: Dict[Tuple, Tuple[float, Any, bool]] = {}   # key -> (stored_at, value, is_error)
_lock = threading.Lock()


def clear() -> None:
    with _lock:
        _store.clear()


def _normalise(arg: Any) -> Any:
    if isinstance(arg, float):
        return round(arg, 2)            # about 1 km
    if isinstance(arg, str):
        return arg.strip().lower()
    return arg


def cached(namespace: str, fresh: int, stale: int) -> Callable:
    """
    Cache a function that returns a dict and reports failure as {"error": ...}.

    fresh : seconds a good value is served without calling upstream
    stale : seconds a good value may still be served if a refresh fails
    """

    def decorator(fn: Callable) -> Callable:
        @functools.wraps(fn)
        def wrapper(*args: Any, **kwargs: Any) -> Any:
            norm = tuple(_normalise(a) for a in args)
            key = (namespace, norm, tuple(sorted(kwargs.items())))
            now = time.monotonic()
            with _lock:
                hit = _store.get(key)
            if hit:
                stored_at, value, is_error = hit
                age = now - stored_at
                if (not is_error and age < fresh) or (is_error and age < _NEGATIVE_SECONDS):
                    return value

            # Float arguments are rounded for the upstream call too (privacy and cache sharing).
            call_args = tuple(round(a, 2) if isinstance(a, float) else a for a in args)
            result = fn(*call_args, **kwargs)
            failed = isinstance(result, dict) and "error" in result

            with _lock:
                if failed:
                    previous = _store.get(key)
                    if previous and not previous[2] and now - previous[0] < stale:
                        # Keep serving the last good value, and retry upstream after the short pause.
                        _store[key] = (now - fresh + _NEGATIVE_SECONDS, previous[1], False)
                        return previous[1]
                    _store[key] = (now, result, True)
                else:
                    _store[key] = (now, result, False)
                if len(_store) > _MAX_ITEMS:
                    for old in sorted(_store, key=lambda k: _store[k][0])[: _MAX_ITEMS // 4]:
                        del _store[old]
            return result

        return wrapper

    return decorator
