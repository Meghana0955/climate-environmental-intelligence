from app.services import llm

CONTEXT = (
    "[Source 1: pollution.txt | Category: Particulate Matter]\n"
    "# PM2.5\n\n## Why PM2.5 Is More Dangerous Than PM10\n\n"
    "partial sentence cut off at the start. The smaller the particle, the deeper it can penetrate into the respiratory system. "
    "PM2.5 particles can reach the alveoli deep in the lungs and enter the bloodstream.\n\n---\n\n"
    "[Source 2: air_quality.txt | Category: Air Quality]\n"
    "| PM2.5 | Category |\n|---|---|\n"
    "Poor air quality is one of the largest environmental health risks globally."
)


def test_demo_answer_quotes_complete_sentences_with_sources():
    answer = llm.build_demo_answer(CONTEXT, question="How dangerous is PM2.5 in the lungs?")
    assert answer.startswith("**Demo mode:**")
    assert "PM2.5 particles can reach the alveoli deep in the lungs" in answer  # matches the question
    assert "(pollution.txt)" in answer
    assert "smaller the particle" not in answer   # no key-word match, so left out
    assert "partial sentence" not in answer       # mid-sentence fragments are skipped
    assert "|---|" not in answer                  # table rows are dropped


def test_demo_answer_appends_live_readings():
    answer = llm.build_demo_answer(CONTEXT, "Location: Chennai\nTemperature: 29C")
    assert "**Live reading**" in answer and "- Temperature: 29C" in answer


def test_demo_answer_handles_empty_context():
    assert "could not find a complete sentence" in llm.build_demo_answer("No relevant information found.")


def test_mock_provider_streams_without_a_key(monkeypatch):
    monkeypatch.setattr(llm.time, "sleep", lambda s: None)
    monkeypatch.setattr(llm, "get_settings", lambda: type("S", (), {"llm_provider": "mock", "llm_api_key": ""})())
    assert llm.llm_available() is True
    text = "".join(llm.stream_answer("How dangerous is PM2.5?", CONTEXT))
    assert "deeper it can penetrate" in text


def test_without_key_or_mock_llm_is_unavailable(monkeypatch):
    monkeypatch.setattr(llm, "get_settings", lambda: type("S", (), {"llm_provider": "gemini", "llm_api_key": "  "})())
    assert llm.llm_available() is False


def test_demo_answer_prefers_sentences_that_match_the_question():
    ctx = (
        "[Source 1: a.txt | Category: X]\n"
        "Wetlands store large amounts of carbon in waterlogged soils for centuries. "
        "Birdwatching is a popular hobby in many coastal regions around the world."
    )
    answer = llm.build_demo_answer(ctx, question="How much carbon do wetlands store?")
    assert "Wetlands store large amounts of carbon" in answer
    assert "Birdwatching" not in answer


def test_demo_answer_falls_back_to_leading_sentences_when_nothing_matches():
    answer = llm.build_demo_answer(CONTEXT, question="zebra migration patterns")
    assert "(pollution.txt)" in answer or "(air_quality.txt)" in answer
