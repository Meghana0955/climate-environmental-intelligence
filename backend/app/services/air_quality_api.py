"""
src/air_quality_api.py

Retrieves current and hourly air-quality data from the
Open-Meteo Air Quality API.  No API key required.

API reference: https://open-meteo.com/en/docs/air-quality-api
"""

import requests

from app.services.cache import cached
from app.services.upstream import http_error
from typing import Optional


AIR_QUALITY_API_URL = "https://air-quality-api.open-meteo.com/v1/air-quality"
REQUEST_TIMEOUT = 10  # seconds

# WHO / EPA guideline thresholds for PM2.5 (μg/m³) — 24-hour averages
# Used only for qualitative status labels, not for calculating a composite AQI.
# Source: WHO Air Quality Guidelines 2021
PM25_THRESHOLDS = [
    (5,   "Good"),
    (15,  "Moderate"),
    (25,  "Unhealthy for Sensitive Groups"),
    (35,  "Unhealthy"),
    (75,  "Very Unhealthy"),
    (float("inf"), "Hazardous"),
]

PM10_THRESHOLDS = [
    (15,  "Good"),
    (45,  "Moderate"),
    (75,  "Unhealthy for Sensitive Groups"),
    (100, "Unhealthy"),
    (200, "Very Unhealthy"),
    (float("inf"), "Hazardous"),
]


def _qualitative_status(value: Optional[float], thresholds: list) -> str:
    """
    Return a human-readable quality label based on documented WHO thresholds.

    Parameters
    ----------
    value      : float or None — measured pollutant concentration
    thresholds : list of (upper_limit, label) tuples, sorted ascending

    Returns
    -------
    str — status label, or "N/A" if value is None
    """
    if value is None:
        return "N/A"
    for limit, label in thresholds:
        if value <= limit:
            return label
    return "Hazardous"


@cached("aq_current", fresh=900, stale=6 * 3600)
def get_current_air_quality(latitude: float, longitude: float) -> dict:
    """
    Fetch the most recent air-quality measurements for a location.

    Pollutants retrieved (where available from the API):
        - PM2.5  (μg/m³)
        - PM10   (μg/m³)
        - CO     (μg/m³)
        - NO2    (μg/m³)
        - SO2    (μg/m³)
        - Ozone  (μg/m³)

    Parameters
    ----------
    latitude  : float
    longitude : float

    Returns
    -------
    dict
        Keys on success (values may be None if the API does not provide them):
            - pm2_5              : float | None
            - pm10               : float | None
            - carbon_monoxide    : float | None
            - nitrogen_dioxide   : float | None
            - sulphur_dioxide    : float | None
            - ozone              : float | None
            - pm2_5_status       : str   — qualitative WHO label
            - pm10_status        : str

        Keys on failure:
            - error : str
    """
    params = {
        "latitude": latitude,
        "longitude": longitude,
        "current": [
            "pm2_5",
            "pm10",
            "carbon_monoxide",
            "nitrogen_dioxide",
            "sulphur_dioxide",
            "ozone",
        ],
        "timezone": "auto",
    }

    try:
        response = requests.get(AIR_QUALITY_API_URL, params=params, timeout=REQUEST_TIMEOUT)
        response.raise_for_status()
        data = response.json()

        current = data.get("current", {})
        if not current:
            return {"error": "Air quality API returned an empty response."}

        pm2_5 = current.get("pm2_5")
        pm10 = current.get("pm10")

        return {
            "pm2_5": pm2_5,
            "pm10": pm10,
            "carbon_monoxide": current.get("carbon_monoxide"),
            "nitrogen_dioxide": current.get("nitrogen_dioxide"),
            "sulphur_dioxide": current.get("sulphur_dioxide"),
            "ozone": current.get("ozone"),
            # Qualitative labels based on WHO 2021 guideline thresholds
            "pm2_5_status": _qualitative_status(pm2_5, PM25_THRESHOLDS),
            "pm10_status": _qualitative_status(pm10, PM10_THRESHOLDS),
        }

    except requests.exceptions.ConnectionError:
        return {"error": "Network unavailable. Cannot reach the air quality API."}
    except requests.exceptions.Timeout:
        return {"error": "Air quality API request timed out. Please try again."}
    except requests.exceptions.HTTPError as exc:
        return http_error(exc, "air-quality service")
    except (KeyError, ValueError) as exc:
        return {"error": f"Unexpected air quality API response: {exc}"}
    except Exception as exc:
        return {"error": f"Air quality data retrieval failed: {exc}"}


@cached("aq_hourly", fresh=1800, stale=6 * 3600)
def get_hourly_air_quality(latitude: float, longitude: float, hours: int = 24) -> dict:
    """
    Fetch hourly air-quality data for trend charts.

    Parameters
    ----------
    latitude  : float
    longitude : float
    hours     : int — number of hours to return (default 24)

    Returns
    -------
    dict
        Keys on success:
            - times      : list[str]   — ISO 8601 timestamps
            - pm2_5      : list[float] — μg/m³
            - pm10       : list[float] — μg/m³
            - ozone      : list[float] — μg/m³
            - no2        : list[float] — μg/m³

        Keys on failure:
            - error : str
    """
    params = {
        "latitude": latitude,
        "longitude": longitude,
        "hourly": [
            "pm2_5",
            "pm10",
            "ozone",
            "nitrogen_dioxide",
            "carbon_monoxide",
            "sulphur_dioxide",
        ],
        "timezone": "auto",
        "forecast_days": 2,
    }

    try:
        response = requests.get(AIR_QUALITY_API_URL, params=params, timeout=REQUEST_TIMEOUT)
        response.raise_for_status()
        data = response.json()

        hourly = data.get("hourly", {})
        if not hourly:
            return {"error": "No hourly air quality data received."}

        times = hourly.get("time", [])

        return {
            "times": times[:hours],
            "pm2_5": hourly.get("pm2_5", [])[:hours],
            "pm10": hourly.get("pm10", [])[:hours],
            "ozone": hourly.get("ozone", [])[:hours],
            "no2": hourly.get("nitrogen_dioxide", [])[:hours],
            "carbon_monoxide": hourly.get("carbon_monoxide", [])[:hours],
            "sulphur_dioxide": hourly.get("sulphur_dioxide", [])[:hours],
        }

    except requests.exceptions.ConnectionError:
        return {"error": "Network unavailable. Cannot reach the air quality API."}
    except requests.exceptions.Timeout:
        return {"error": "Air quality API request timed out."}
    except requests.exceptions.HTTPError as exc:
        return http_error(exc, "air-quality service")
    except Exception as exc:
        return {"error": f"Hourly air quality retrieval failed: {exc}"}
