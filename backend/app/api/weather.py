"""Routes for geocoding and live weather / air-quality data (Open-Meteo)."""

from fastapi import APIRouter, HTTPException, Query

from app.services import air_quality_api, geocoding, weather_api

router = APIRouter(tags=["live data"])


def _raise_on_error(payload: dict) -> dict:
    """The service layer reports failures as {"error": ...}. 503 when the provider is rate limiting us, else 502."""
    if "error" in payload:
        status = 503 if payload.get("rate_limited") else 502
        raise HTTPException(status_code=status, detail=payload["error"], headers={"Retry-After": "60"} if status == 503 else None)
    return payload


@router.get("/geocode")
def geocode(city: str = Query(..., min_length=1, max_length=100)):
    """Resolve a city name to coordinates."""
    result = geocoding.geocode_city(city)
    if result is None:
        raise HTTPException(status_code=404, detail=f"No location found for '{city}'.")
    return _raise_on_error(result)  # the service reports network failures as {"error": ...}


@router.get("/geocode/reverse")
def reverse_geocode(lat: float = Query(..., ge=-90, le=90), lon: float = Query(..., ge=-180, le=180)):
    """Name the place at these coordinates (falls back to "Your location")."""
    return geocoding.reverse_geocode(lat, lon)


@router.get("/weather/current")
def current_weather(lat: float = Query(..., ge=-90, le=90), lon: float = Query(..., ge=-180, le=180)):
    return _raise_on_error(weather_api.get_current_weather(lat, lon))


@router.get("/weather/hourly")
def hourly_weather(
    lat: float = Query(..., ge=-90, le=90),
    lon: float = Query(..., ge=-180, le=180),
    hours: int = Query(24, ge=1, le=72),
):
    return _raise_on_error(weather_api.get_hourly_weather(lat, lon, hours))


@router.get("/air-quality/current")
def current_air_quality(lat: float = Query(..., ge=-90, le=90), lon: float = Query(..., ge=-180, le=180)):
    return _raise_on_error(air_quality_api.get_current_air_quality(lat, lon))


@router.get("/air-quality/hourly")
def hourly_air_quality(
    lat: float = Query(..., ge=-90, le=90),
    lon: float = Query(..., ge=-180, le=180),
    hours: int = Query(24, ge=1, le=72),
):
    return _raise_on_error(air_quality_api.get_hourly_air_quality(lat, lon, hours))
