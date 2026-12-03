"""Find a place named in a question about current conditions, e.g. "Is the air safe in Lincoln today?"."""

import re
from typing import Optional

from app.schemas.chat import LocationContext
from app.services import geocoding

# Only questions about *current conditions* trigger a lookup, so "climate change in Antarctica"
# does not fetch weather for Antarctica.
_CONDITIONS = re.compile(
    r"\b(air|aqi|pm\s?2\.?5|pm\s?10|smog|pollut\w*|breath\w*|weather|temperature|hot|cold|rain\w*|wind\w*|humid\w*|"
    r"uv|sun\w*|forecast|safe|today|tonight|now|currently|right now)\b",
    re.I,
)
# "in Lincoln", "for New York", "near Bengaluru, India" (capitalised words after a preposition)
_PLACE = re.compile(
    r"\b(?:in|at|for|near|around)\s+(?:the\s+city\s+of\s+)?"
    r"([A-Z][A-Za-z.'’-]+(?:(?:,\s*|\s+)[A-Z][A-Za-z.'’-]+){0,3})"
)
_NOT_PLACES = {"I", "The", "A", "An", "My", "Our", "Your", "This", "That", "These", "Those", "It"}


def candidate_name(question: str) -> Optional[str]:
    """The first capitalised place-like phrase after in/at/for/near/around, if the question is about conditions."""
    if not _CONDITIONS.search(question):
        return None
    for match in _PLACE.finditer(question):
        name = match.group(1).strip(" ,.")
        if name and name.split()[0] not in _NOT_PLACES:
            return name
    return None


def find_place_in_question(question: str) -> Optional[LocationContext]:
    """Resolve a named place to coordinates (most populous match). None if there is none or it can't be found."""
    name = candidate_name(question)
    if not name:
        return None
    try:
        found = geocoding.geocode_city(name)
    except Exception:
        return None
    if not found or "error" in found:
        return None
    return LocationContext(name=found["display_name"], latitude=found["latitude"], longitude=found["longitude"])
