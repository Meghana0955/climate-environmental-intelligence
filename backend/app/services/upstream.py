"""Shared, user-friendly wording for failures of the free weather and geocoding services."""

import requests


def http_error(exc: requests.exceptions.HTTPError, service: str) -> dict:
    """
    An {"error": ...} dict that never contains the request URL (it would show exact coordinates).
    rate_limited is set for HTTP 429 so the API can answer 503 instead of 502.
    """
    status = exc.response.status_code if exc.response is not None else None
    if status == 429:
        return {
            "error": f"The {service} is busy right now (too many requests). Please try again in a minute.",
            "rate_limited": True,
        }
    return {"error": f"The {service} returned an error (HTTP {status}). Please try again shortly."}
