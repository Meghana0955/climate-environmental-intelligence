"""
Check that Gemini works with your key, and find the settings that do.

Reads backend/.env like the app does, lists the Flash models your key can use, asks one small
grounded question through the same code the chat uses, and times it. If the configured setup
fails it tries the other API and a lower-risk thinking setting, then tells you what to put in
backend/.env. The key is never printed.

Usage (from backend/, venv active):
    python -m scripts.check_llm
"""

import sys
import time
from types import SimpleNamespace
from typing import Optional, Tuple

from google import genai

from app.core.config import get_settings
from app.services.llm import LLMError, build_input, classify_error, llm_available, stream_gemini

QUESTION = "Why are PM2.5 particles dangerous?"
CONTEXT = (
    "[Source 1: pollution.txt | Category: Particulate Matter]\n"
    "PM2.5 particles are about 30 times smaller than a single human hair. Because they are so fine, they can "
    "reach the alveoli deep in the lungs and enter the bloodstream."
)


def attempt(settings, api: str, level: str) -> Tuple[bool, str, Optional[float]]:
    """Run one call. Returns (ok, text or error message, seconds until the first text)."""
    trial = SimpleNamespace(**{**vars(settings), "llm_api": api, "llm_thinking_level": level}) if hasattr(settings, "__dict__") \
        else settings
    start = time.monotonic()
    first = None
    parts = []
    try:
        for piece in stream_gemini(trial, build_input(QUESTION, CONTEXT), api):
            if first is None:
                first = time.monotonic() - start
            parts.append(piece)
    except LLMError as exc:
        return False, f"{exc.kind}: {exc.message}", None
    except Exception as exc:
        err = classify_error(exc, settings.llm_model)
        return False, f"{err.kind}: {err.message}", None
    text = "".join(parts).strip()
    if not text:
        return False, "empty: the model returned no text (try a lower GEMINI_THINKING_LEVEL or a larger GEMINI_MAX_OUTPUT_TOKENS)", None
    return True, text, first


def main() -> int:
    s = get_settings()
    key = s.llm_api_key.strip()
    print(f"provider       : {s.llm_provider}")
    print(f"model          : {s.llm_model}")
    print(f"api            : {s.llm_api}")
    print(f"thinking level : {s.llm_thinking_level or '(model default)'}")
    print(f"max output     : {s.llm_max_output_tokens} tokens")
    print(f"key set        : {'yes (%d characters)' % len(key) if key else 'no'}")

    if s.llm_provider.lower() == "mock":
        print("\nDemo mode is on (LLM_PROVIDER=mock): no model is called. Set LLM_PROVIDER=gemini to test Gemini.")
        return 0
    if not llm_available():
        print("\nFAIL: no API key. Put GEMINI_API_KEY=... in backend/.env (never in source code), then run this again.")
        return 1

    try:
        client = genai.Client(api_key=key)
        names = sorted(
            m.name.removeprefix("models/")
            for m in client.models.list()
            if "generateContent" in (getattr(m, "supported_actions", None) or []) and "flash" in (m.name or "").lower()
        )
        print("\nFlash models this key can use:")
        for n in names:
            print(f"  - {n}{'   <-- configured' if n == s.llm_model else ''}")
        if s.llm_model not in names and not s.llm_model.endswith("-latest"):
            print(f"\nNote: '{s.llm_model}' is not in that list. Set GEMINI_MODEL to one of the names above if the test fails.")
    except Exception as exc:  # listing is a convenience; the real test follows
        err = classify_error(exc, s.llm_model)
        print(f"\nCould not list models ({err.kind}): {err.message}")

    print(f"\nAsking: '{QUESTION}' using api={s.llm_api}, thinking={s.llm_thinking_level or 'default'} ...")
    ok, result, first = attempt(s, s.llm_api, s.llm_thinking_level)
    if ok:
        print(f"\nOK. First text after {first:.1f}s. The model answered:\n")
        print(result)
        print("\nYour settings work. Restart the backend and use the app.")
        return 0

    print(f"\nFAIL with your settings ({result})")
    if result.startswith(("invalid_key", "quota", "permission")):
        print("\nThis is about the key or account, not the settings, so trying other settings would not help.")
        print("Create or copy a key at https://aistudio.google.com/app/apikey, paste it as GEMINI_API_KEY in backend/.env, and run this again.")
        return 1
    other = "generate_content" if s.llm_api == "interactions" else "interactions"
    tries = [(other, s.llm_thinking_level), (s.llm_api, "")]
    if other and s.llm_thinking_level:
        tries.append((other, ""))
    for api, level in tries:
        print(f"\nTrying api={api}, thinking={level or 'default'} ...")
        ok2, res2, first2 = attempt(s, api, level)
        if ok2:
            print(f"OK ({first2:.1f}s to first text). Set this in backend/.env:\n")
            print(f"  GEMINI_API={api}")
            print(f"  GEMINI_THINKING_LEVEL={level}")
            print("\nThen restart the backend.")
            return 0
        print(f"  failed ({res2})")
    print("\nNothing worked. If the message above says the key is invalid, create a new key at "
          "https://aistudio.google.com/app/apikey. If it says the model was not found, set GEMINI_MODEL to a name from the list.")
    return 1


if __name__ == "__main__":
    sys.exit(main())
