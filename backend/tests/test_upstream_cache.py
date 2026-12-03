import pytest
import requests
from fastapi.testclient import TestClient

from app.main import app
from app.services import cache, geocoding, weather_api
from app.services.upstream import http_error

client = TestClient(app)


class Clock:
    def __init__(self):
        self.now = 1000.0

    def __call__(self):
        return self.now


@pytest.fixture
def clock(monkeypatch):
    c = Clock()
    monkeypatch.setattr(cache.time, "monotonic", c)
    return c


def make(results):
    """A cached function that returns the next item of `results` each time it is really called."""
    calls = []

    @cache.cached("t", fresh=100, stale=1000)
    def fn(lat, lon):
        calls.append((lat, lon))
        return results[min(len(calls), len(results)) - 1]

    return fn, calls


def test_a_fresh_value_is_served_without_calling_upstream(clock):
    fn, calls = make([{"v": 1}])
    assert fn(1.0, 2.0) == {"v": 1} and fn(1.0, 2.0) == {"v": 1}
    assert len(calls) == 1


def test_nearby_coordinates_share_an_entry_and_are_rounded_upstream(clock):
    fn, calls = make([{"v": 1}])
    fn(12.528165122868119, 77.7918689222158)
    fn(12.5301, 77.7899)                      # about 200 m away: same entry
    assert calls == [(12.53, 77.79)]          # only rounded coordinates ever left the server


def test_value_is_refreshed_after_it_goes_stale_in_the_fresh_sense(clock):
    fn, calls = make([{"v": 1}, {"v": 2}])
    fn(1.0, 2.0)
    clock.now += 101
    assert fn(1.0, 2.0) == {"v": 2} and len(calls) == 2


def test_last_good_value_is_served_when_a_refresh_fails(clock):
    fn, calls = make([{"v": 1}, {"error": "429"}])
    fn(1.0, 2.0)
    clock.now += 101
    assert fn(1.0, 2.0) == {"v": 1}           # not the error
    assert len(calls) == 2
    assert fn(1.0, 2.0) == {"v": 1} and len(calls) == 2   # short pause before trying upstream again


def test_upstream_is_retried_after_the_short_pause(clock):
    fn, calls = make([{"v": 1}, {"error": "429"}, {"v": 3}])
    fn(1.0, 2.0)
    clock.now += 101
    fn(1.0, 2.0)                              # refresh fails, stale served
    clock.now += 20                           # longer than the pause
    assert fn(1.0, 2.0) == {"v": 3}


def test_a_failure_with_nothing_cached_is_reported_then_remembered_briefly(clock):
    fn, calls = make([{"error": "busy"}, {"v": 1}])
    assert fn(1.0, 2.0) == {"error": "busy"}
    assert fn(1.0, 2.0) == {"error": "busy"} and len(calls) == 1   # burst does not hammer upstream
    clock.now += 16
    assert fn(1.0, 2.0) == {"v": 1}


def test_an_old_value_is_not_served_forever(clock):
    fn, calls = make([{"v": 1}, {"error": "429"}])
    fn(1.0, 2.0)
    clock.now += 1001                         # beyond the stale window
    assert fn(1.0, 2.0) == {"error": "429"}


def test_different_places_do_not_share_entries(clock):
    fn, calls = make([{"v": 1}, {"v": 2}])
    assert fn(1.0, 2.0) != fn(40.0, -70.0) and len(calls) == 2


# ── friendly errors ──────────────────────────────────────────────────────────

def _http_error(status, url="https://api.open-meteo.com/v1/forecast?latitude=12.528165&longitude=77.79187"):
    response = requests.Response()
    response.status_code = status
    response.url = url
    return requests.exceptions.HTTPError(f"{status} Client Error for url: {url}", response=response)


def test_429_becomes_a_friendly_rate_limited_message_without_the_url():
    err = http_error(_http_error(429), "weather service")
    assert err["rate_limited"] is True and "busy right now" in err["error"]
    assert "open-meteo" not in err["error"] and "12.528" not in err["error"]


def test_other_http_errors_do_not_leak_the_url_either():
    err = http_error(_http_error(500), "weather service")
    assert "HTTP 500" in err["error"] and "latitude" not in err["error"] and "rate_limited" not in err


def test_weather_service_hides_coordinates_when_rate_limited(monkeypatch):
    def refuse(*a, **k):
        class R:
            def raise_for_status(self):
                raise _http_error(429)
        return R()

    monkeypatch.setattr(weather_api.requests, "get", refuse)
    result = weather_api.get_current_weather(12.528165122868119, 77.7918689222158)
    assert result["rate_limited"] is True and "12.528" not in str(result)


def test_route_answers_503_with_retry_after_when_rate_limited(monkeypatch):
    monkeypatch.setattr(
        "app.api.weather.weather_api.get_current_weather",
        lambda lat, lon: {"error": "The weather service is busy right now.", "rate_limited": True},
    )
    res = client.get("/api/weather/current", params={"lat": 12.5, "lon": 77.7})
    assert res.status_code == 503 and res.headers["retry-after"] == "60"
    assert "busy" in res.json()["detail"]


# ── reverse geocoding: failures are never cached as if they were answers ─────

def test_a_failed_place_lookup_is_not_cached_for_a_day(monkeypatch, clock):
    answers = iter([requests.exceptions.ConnectionError(), {"city": "Chennai", "countryName": "India", "principalSubdivision": "Tamil Nadu"}])

    def fake_get(*a, **k):
        nxt = next(answers)
        if isinstance(nxt, Exception):
            raise nxt

        class R:
            def raise_for_status(self): pass
            def json(self): return nxt
        return R()

    monkeypatch.setattr(geocoding.requests, "get", fake_get)
    assert geocoding.reverse_geocode(13.08, 80.27)["name"] == "Your location"
    clock.now += 16                           # past the short failure pause
    assert geocoding.reverse_geocode(13.08, 80.27)["display_name"] == "Chennai, Tamil Nadu, India"
