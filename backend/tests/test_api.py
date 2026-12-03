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
