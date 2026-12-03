import pytest

from app.services import places


@pytest.mark.parametrize(
    "question,expected",
    [
        ("Is the air safe to breathe in Lincoln today?", "Lincoln"),
        ("What's the weather like in New York right now?", "New York"),
        ("How is the air quality near Bengaluru, India?", "Bengaluru, India"),
        ("Is it safe to go outside in the city of Paris today?", "Paris"),
        ("Is the air OK for running around Delhi?", "Delhi"),
    ],
)
def test_named_place_is_found_for_condition_questions(question, expected):
    assert places.candidate_name(question) == expected


@pytest.mark.parametrize(
    "question",
    [
        "What causes climate change in Antarctica?",   # not about current conditions
        "Is the air safe to breathe today?",           # no place named
        "How dangerous is PM2.5 in the lungs?",        # lowercase after "in"
        "Is it safe in the I mean the park today?",    # not place-like
    ],
)
def test_no_place_when_not_about_current_conditions_or_none_named(question):
    assert places.candidate_name(question) is None


def test_place_is_resolved_with_coordinates(monkeypatch):
    monkeypatch.setattr(
        places.geocoding, "geocode_city",
        lambda name: {"display_name": "Lincoln, Nebraska, United States", "latitude": 40.8, "longitude": -96.7},
    )
    loc = places.find_place_in_question("Is the air safe to breathe in Lincoln today?")
    assert loc.name == "Lincoln, Nebraska, United States" and loc.latitude == 40.8


@pytest.mark.parametrize("result", [None, {"error": "Network unavailable."}])
def test_unresolvable_place_gives_none(monkeypatch, result):
    monkeypatch.setattr(places.geocoding, "geocode_city", lambda name: result)
    assert places.find_place_in_question("Is the air safe in Atlantis today?") is None


def test_geocoder_exceptions_are_swallowed(monkeypatch):
    def boom(name):
        raise RuntimeError("down")

    monkeypatch.setattr(places.geocoding, "geocode_city", boom)
    assert places.find_place_in_question("Is the air safe in Lincoln today?") is None
