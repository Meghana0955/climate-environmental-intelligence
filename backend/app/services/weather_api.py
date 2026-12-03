"""
src/weather_api.py

Retrieves current weather data from the Open-Meteo Weather API.
No API key required — completely free.

API reference: https://open-meteo.com/en/docs
"""

import requests

from app.services.cache import cached
from app.services.upstream import http_error
from typing import Optional


WEATHER_API_URL = "https://api.open-meteo.com/v1/forecast"
REQUEST_TIMEOUT = 10  # seconds

# WMO Weather Interpretation Codes → human-readable descriptions
# Source: https://open-meteo.com/en/docs#weathervariables
WMO_CODES = {
    0:  "Clear sky",
    1:  "Mainly clear",
    2:  "Partly cloudy",
    3:  "Overcast",
    45: "Fog",
    48: "Icy fog",
    51: "Light drizzle",
    53: "Moderate drizzle",
    55: "Dense drizzle",
    61: "Slight rain",
    63: "Moderate rain",
    65: "Heavy rain",
    71: "Slight snow",
    73: "Moderate snow",
    75: "Heavy snow",
    77: "Snow grains",
    80: "Slight rain showers",
    81: "Moderate rain showers",
    82: "Violent rain showers",
    85: "Slight snow showers",
    86: "Heavy snow showers",
    95: "Thunderstorm",
    96: "Thunderstorm with slight hail",
    99: "Thunderstorm with heavy hail",
}


@cached("weather_current", fresh=600, stale=6 * 3600)
def get_current_weather(latitude: float, longitude: float) -> dict:
    """
    Fetch current weather conditions for a given location.

    Parameters
    ----------
    latitude  : float
    longitude : float

    Returns
    -------
    dict
        Keys on success:
            - temperature_2m        : float  — °C
            - apparent_temperature  : float  — °C (feels-like)
            - relative_humidity_2m  : int    — %
            - wind_speed_10m        : float  — km/h
            - weather_code          : int    — WMO code
            - weather_description   : str
            - wind_direction_10m    : float  — degrees
            - surface_pressure      : float  — hPa
            - precipitation         : float  — mm
            - uv_index              : float | None
            - is_day                : int    — 1 by day, 0 at night

        Keys on failure:
            - error : str  — human-readable error message
    """
    params = {
        "latitude": latitude,
        "longitude": longitude,
        "current": [
            "temperature_2m",
            "relative_humidity_2m",
            "apparent_temperature",
            "precipitation",
            "weather_code",
            "surface_pressure",
            "wind_speed_10m",
            "wind_direction_10m",
            "uv_index",
            "is_day",
        ],
        "wind_speed_unit": "kmh",
        "timezone": "auto",
    }

    try:
        response = requests.get(WEATHER_API_URL, params=params, timeout=REQUEST_TIMEOUT)
        response.raise_for_status()
        data = response.json()

        current = data.get("current", {})
        if not current:
            return {"error": "Weather API returned an empty response."}

        weather_code = current.get("weather_code", -1)
        weather_desc = WMO_CODES.get(weather_code, "Unknown")

        return {
            "temperature_2m": current.get("temperature_2m"),
            "apparent_temperature": current.get("apparent_temperature"),
            "relative_humidity_2m": current.get("relative_humidity_2m"),
            "wind_speed_10m": current.get("wind_speed_10m"),
            "wind_direction_10m": current.get("wind_direction_10m"),
            "weather_code": weather_code,
            "weather_description": weather_desc,
            "surface_pressure": current.get("surface_pressure"),
            "precipitation": current.get("precipitation"),
            "uv_index": current.get("uv_index"),
            "is_day": current.get("is_day"),
        }

    except requests.exceptions.ConnectionError:
        return {"error": "Network unavailable. Cannot reach the weather API."}
    except requests.exceptions.Timeout:
        return {"error": "Weather API request timed out. Please try again."}
    except requests.exceptions.HTTPError as exc:
        return http_error(exc, "weather service")
    except (KeyError, ValueError) as exc:
        return {"error": f"Unexpected weather API response: {exc}"}
    except Exception as exc:
        return {"error": f"Weather data retrieval failed: {exc}"}


@cached("weather_hourly", fresh=1800, stale=6 * 3600)
def get_hourly_weather(latitude: float, longitude: float, hours: int = 24) -> dict:
    """
    Fetch hourly temperature data for trend charts.

    Parameters
    ----------
    latitude  : float
    longitude : float
    hours     : int — number of past + future hours to retrieve (default 24)

    Returns
    -------
    dict
        Keys on success:
            - times         : list[str]   — ISO 8601 timestamps
            - temperature   : list[float] — °C
            - humidity      : list[int]   — %
            - wind_speed    : list[float] — km/h

        Keys on failure:
            - error : str
    """
    params = {
        "latitude": latitude,
        "longitude": longitude,
        "hourly": [
            "temperature_2m",
            "relative_humidity_2m",
            "wind_speed_10m",
        ],
        "wind_speed_unit": "kmh",
        "timezone": "auto",
        "forecast_days": 2,   # today + tomorrow → gives enough data points
    }

    try:
        response = requests.get(WEATHER_API_URL, params=params, timeout=REQUEST_TIMEOUT)
        response.raise_for_status()
        data = response.json()

        hourly = data.get("hourly", {})
        if not hourly:
            return {"error": "No hourly weather data received."}

        times = hourly.get("time", [])
        temperature = hourly.get("temperature_2m", [])
        humidity = hourly.get("relative_humidity_2m", [])
        wind_speed = hourly.get("wind_speed_10m", [])

        # Trim to requested number of hours
        return {
            "times": times[:hours],
            "temperature": temperature[:hours],
            "humidity": humidity[:hours],
            "wind_speed": wind_speed[:hours],
        }

    except requests.exceptions.ConnectionError:
        return {"error": "Network unavailable. Cannot reach the weather API."}
    except requests.exceptions.Timeout:
        return {"error": "Weather API request timed out."}
    except requests.exceptions.HTTPError as exc:
        return http_error(exc, "weather service")
    except Exception as exc:
        return {"error": f"Hourly weather retrieval failed: {exc}"}
