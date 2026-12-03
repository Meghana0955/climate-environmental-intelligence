from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_health():
    res = client.get("/health")
    assert res.status_code == 200
    assert res.json()["status"] == "ok"


def test_geocode_not_found(monkeypatch):
    monkeypatch.setattr("app.api.weather.geocoding.geocode_city", lambda city: None)
    res = client.get("/api/geocode", params={"city": "Nowhereville"})
    assert res.status_code == 404


def test_weather_upstream_error_maps_to_502(monkeypatch):
    monkeypatch.setattr(
        "app.api.weather.weather_api.get_current_weather",
        lambda lat, lon: {"error": "Network unavailable."},
    )
    res = client.get("/api/weather/current", params={"lat": 12.9, "lon": 77.6})
    assert res.status_code == 502


def test_weather_rejects_bad_coordinates():
    res = client.get("/api/weather/current", params={"lat": 123, "lon": 0})
    assert res.status_code == 422


def test_geocode_upstream_error_maps_to_502(monkeypatch):
    monkeypatch.setattr("app.api.weather.geocoding.geocode_city", lambda c: {"error": "Network unavailable."})
    assert client.get("/api/geocode", params={"city": "Paris"}).status_code == 502


def test_reverse_geocode_builds_display_name(monkeypatch):
    class Resp:
        def raise_for_status(self): pass
        def json(self): return {"city": "Chennai", "principalSubdivision": "Tamil Nadu", "countryName": "India"}

    monkeypatch.setattr("app.services.geocoding.requests.get", lambda *a, **k: Resp())
    res = client.get("/api/geocode/reverse", params={"lat": 13.08, "lon": 80.27})
    assert res.status_code == 200
    assert res.json()["display_name"] == "Chennai, Tamil Nadu, India"


def test_reverse_geocode_falls_back_when_upstream_fails(monkeypatch):
    import requests

    def boom(*a, **k):
        raise requests.exceptions.ConnectionError()

    monkeypatch.setattr("app.services.geocoding.requests.get", boom)
    res = client.get("/api/geocode/reverse", params={"lat": 1, "lon": 2})
    assert res.json()["name"] == "Your location" and res.json()["latitude"] == 1
