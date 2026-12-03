"""
src/geocoding.py

Converts a city name into geographic coordinates using the
Open-Meteo Geocoding API (no API key required).

Public API: https://geocoding-api.open-meteo.com/v1/search
"""

import requests

from app.services.cache import cached
from app.services.upstream import http_error
from typing import Optional


GEOCODING_API_URL = "https://geocoding-api.open-meteo.com/v1/search"
REQUEST_TIMEOUT = 10  # seconds

# The Open-Meteo dataset indexes cities under their official name only, with
# no alias matching — so common historical/colloquial names for major cities
# return no match, or worse, mismatch to an obscure same-named place (e.g.
# "Bangalore" alone resolves to a small town in Pakistan rather than the
# 8.5M-person Indian city, which is indexed only as "Bengaluru"). This map
# lets those queries fall through to the name the API actually recognises.
CITY_ALIASES = {
    "bangalore": "Bengaluru",
    "bombay": "Mumbai",
    "calcutta": "Kolkata",
    "madras": "Chennai",
    "peking": "Beijing",
    "canton": "Guangzhou",
    "saigon": "Ho Chi Minh City",
    "rangoon": "Yangon",
}


@cached("geocode", fresh=24 * 3600, stale=7 * 24 * 3600)
def geocode_city(city_name: str) -> Optional[dict]:
    """
    Convert a city name into geographic coordinates.

    Parameters
    ----------
    city_name : str
        The city name entered by the user (e.g., "Bangalore", "London").

    Returns
    -------
    dict or None
        A dictionary with keys:
            - name        : str  — resolved city name
            - country     : str  — country name
            - latitude    : float
            - longitude   : float
            - display_name: str  — formatted label for the UI
        Returns None if the city is not found or the request fails.
    """
    if not city_name or not city_name.strip():
        return None

    query = city_name.strip()
    queries = [query]
    alias = CITY_ALIASES.get(query.lower())
    if alias:
        queries.append(alias)

    try:
        all_results = []
        for q in queries:
            params = {
                "name": q,
                "count": 10,   # fetch several candidates so we can rank them
                "language": "en",
                "format": "json",
            }
            response = requests.get(GEOCODING_API_URL, params=params, timeout=REQUEST_TIMEOUT)
            response.raise_for_status()
            all_results.extend(response.json().get("results") or [])

        if not all_results:
            return None  # city not found

        # The API's default ranking is not population-aware, so an obscure
        # village can outrank a well-known metropolis for the same query.
        # Prefer the most populous candidate when population data is available.
        best = max(all_results, key=lambda r: r.get("population") or 0)
        country = best.get("country", "")
        admin1 = best.get("admin1", "")   # state / province

        # Build a human-readable display name
        parts = [best.get("name", city_name)]
        if admin1:
            parts.append(admin1)
        if country:
            parts.append(country)
        display_name = ", ".join(parts)

        return {
            "name": best.get("name", city_name),
            "country": country,
            "latitude": float(best["latitude"]),
            "longitude": float(best["longitude"]),
            "display_name": display_name,
        }

    except requests.exceptions.ConnectionError:
        return {"error": "Network unavailable. Please check your internet connection."}
    except requests.exceptions.Timeout:
        return {"error": "Geocoding request timed out. Please try again."}
    except requests.exceptions.HTTPError as exc:
        return http_error(exc, "location search service")
    except (KeyError, ValueError) as exc:
        return {"error": f"Unexpected geocoding response format: {exc}"}
    except Exception as exc:
        return {"error": f"Geocoding failed: {exc}"}


REVERSE_GEOCODING_API_URL = "https://api.bigdatacloud.net/data/reverse-geocode-client"


@cached("reverse_geocode", fresh=24 * 3600, stale=7 * 24 * 3600)
def _lookup_place_name(latitude: float, longitude: float) -> dict:
    """Ask BigDataCloud (free, keyless) what is at these coordinates. Failures are {"error": ...}."""
    try:
        response = requests.get(
            REVERSE_GEOCODING_API_URL,
            params={"latitude": latitude, "longitude": longitude, "localityLanguage": "en"},
            timeout=REQUEST_TIMEOUT,
        )
        response.raise_for_status()
        data = response.json()
    except (requests.exceptions.RequestException, ValueError):
        return {"error": "Place lookup unavailable."}

    name = data.get("city") or data.get("locality") or data.get("principalSubdivision")
    if not name:
        return {"error": "No place name for these coordinates."}
    country = data.get("countryName", "")
    region = data.get("principalSubdivision", "")
    parts = [name] + ([region] if region and region != name else []) + ([country] if country else [])
    return {"name": name, "country": country, "display_name": ", ".join(parts)}


def reverse_geocode(latitude: float, longitude: float) -> dict:
    """
    Turn coordinates into a place name (used for "your current location").

    Open-Meteo has no reverse geocoding, so this uses BigDataCloud's free, keyless client
    endpoint. It receives only the coordinates (rounded to about 1 km), sent from this server,
    and nothing is stored. Successful lookups are cached; if the lookup fails the name falls
    back to "Your location" so weather still works (the fallback itself is never cached).

    Returns {name, country, display_name, latitude, longitude}.
    """
    found = _lookup_place_name(latitude, longitude)
    if "error" in found:
        return {"name": "Your location", "country": "", "display_name": "Your location",
                "latitude": latitude, "longitude": longitude}
    return {**found, "latitude": latitude, "longitude": longitude}


def is_valid_coordinates(latitude: float, longitude: float) -> bool:
    """
    Validate that a latitude/longitude pair is within legal range.

    Parameters
    ----------
    latitude  : float  — must be in [-90, 90]
    longitude : float  — must be in [-180, 180]

    Returns
    -------
    bool
    """
    return -90.0 <= latitude <= 90.0 and -180.0 <= longitude <= 180.0
