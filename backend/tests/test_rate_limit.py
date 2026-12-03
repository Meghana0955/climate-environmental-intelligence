from app.core import rate_limit
from app.core.rate_limit import SlidingWindowLimiter


def test_blocks_after_limit_and_reports_retry_time():
    lim = SlidingWindowLimiter()
    assert [lim.check("k", 3, 60) for _ in range(3)] == [None, None, None]
    retry = lim.check("k", 3, 60)
    assert retry is not None and 1 <= retry <= 61


def test_keys_are_independent():
    lim = SlidingWindowLimiter()
    lim.check("a", 1, 60)
    assert lim.check("a", 1, 60) is not None
    assert lim.check("b", 1, 60) is None


def test_window_expires(monkeypatch):
    clock = [1000.0]
    monkeypatch.setattr(rate_limit.time, "monotonic", lambda: clock[0])
    lim = SlidingWindowLimiter()
    assert lim.check("k", 1, 10) is None
    assert lim.check("k", 1, 10) is not None
    clock[0] += 11
    assert lim.check("k", 1, 10) is None


class _Req:
    def __init__(self, xff, host="10.0.0.1"):
        self.headers = {"x-forwarded-for": xff} if xff else {}
        self.client = type("C", (), {"host": host})()


def test_forwarded_header_ignored_unless_proxy_hops_configured(monkeypatch):
    spoofed = _Req("6.6.6.6, 1.2.3.4")
    assert rate_limit.client_ip(spoofed) == "10.0.0.1"

    monkeypatch.setattr(rate_limit, "get_settings", lambda: type("S", (), {"trusted_proxy_hops": 1})())
    assert rate_limit.client_ip(spoofed) == "1.2.3.4"  # taken from the right, not the spoofable left
