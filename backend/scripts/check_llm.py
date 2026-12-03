"""
Check that the configured LLM works, without printing your API key.

Reads backend/.env like the app does, lists the Flash models your key can use,
and runs one small grounded question through the same code path as the chat.

Usage (from backend/, venv active):
    python -m scripts.check_llm
"""

import sys

from google import genai

from app.core.config import get_settings
from app.services.llm import LLMError, classify_error, llm_available, stream_answer

CONTEXT = (
    "[Source 1: pollution.txt | Category: Particulate Matter]\n"
    "PM2.5 particles are about 30 times smaller than a single human hair. Because they are so fine, they can "
    "reach the alveoli deep in the lungs and enter the bloodstream."
)


def main() -> int:
    s = get_settings()
    print(f"provider : {s.llm_provider}")
    print(f"model    : {s.llm_model}")
    print(f"key set  : {'yes (%d characters)' % len(s.llm_api_key.strip()) if s.llm_api_key.strip() else 'no'}")

    if s.llm_provider.lower() == "mock":
        print("\nDemo mode is on (LLM_PROVIDER=mock): no model is called. Set LLM_PROVIDER=gemini to test Gemini.")
        return 0
    if not llm_available():
        print("\nFAIL: no API key. Put LLM_API_KEY=... in backend/.env (never in source code).")
        return 1

    try:
        client = genai.Client(api_key=s.llm_api_key)
        names = []
        for m in client.models.list():
            actions = getattr(m, "supported_actions", None) or []
            if "generateContent" in actions and "flash" in (m.name or "").lower():
                names.append(m.name.removeprefix("models/"))
        print("\nFlash models this key can use:")
        for n in sorted(names):
            print(f"  - {n}{'   <-- configured' if n == s.llm_model else ''}")
        if s.llm_model not in names and not s.llm_model.endswith("-latest"):
            print(f"\nNote: '{s.llm_model}' is not in that list. Set LLM_MODEL to one of the names above if the test below fails.")
    except Exception as exc:  # listing is a convenience; the real test follows
        err = classify_error(exc, s.llm_model)
        print(f"\nCould not list models ({err.kind}): {err.message}")

    print("\nAsking: 'Why are PM2.5 particles dangerous?' ...")
    try:
        text = "".join(stream_answer("Why are PM2.5 particles dangerous?", CONTEXT))
    except LLMError as exc:
        print(f"\nFAIL ({exc.kind}): {exc.message}")
        return 1
    print("\nOK. The model answered:\n")
    print(text.strip())
    return 0


if __name__ == "__main__":
    sys.exit(main())
