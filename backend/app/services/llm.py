"""
LLM integration, isolated so the provider can be swapped.

Default provider : Google Gemini (google-genai SDK), free tier
Configuration    : LLM_API_KEY / LLM_MODEL in settings

The prompt enforces grounded answering:
  - Answer using only the supplied knowledge-base context
  - Clearly distinguish knowledge-base facts from live API measurements
  - State explicitly when context is insufficient

Failures raise LLMError (the API layer maps them to HTTP errors) instead of
returning warning strings as answers.
"""

import copy
import logging
import queue
import re
import threading
import time
from typing import Iterator, List, Optional

from google import genai
from google.genai import types as genai_types

from app.core.config import get_settings

logger = logging.getLogger(__name__)


class LLMError(Exception):
    """Raised when answer generation fails. `kind` is one of: not_configured,
    invalid_key, quota, failed."""

    def __init__(self, kind: str, message: str):
        super().__init__(message)
        self.kind = kind
        self.message = message


# ── Prompt template ──────────────────────────────────────────────────────────

_SYSTEM_PROMPT = """You are Climate Almanac, a friendly environmental science assistant. Answer the user's \
question directly, in plain natural language, using ONLY the KNOWLEDGE BASE CONTEXT and the LIVE DATA \
supplied in the user's message.

How to answer:
1. Start with a direct answer in one short sentence, such as "Yes, for most people.", "No, it's best to \
avoid it.", or "It depends on who you are." For "is it safe" questions, decide using the AIR QUALITY GUIDE \
in the message, and say who should take extra care.
2. Then explain briefly why: mention the relevant live readings with their units and what they mean, and \
add the most relevant facts and practical tips from the knowledge base.
3. Never just list the data. Interpret it for the person and end with a clear, practical takeaway.
4. The LIVE DATA names the place its readings are for. Say which place you used, copying the full name from the \
Location line with its region and country (place names can be ambiguous, e.g. Lincoln). If the question is \
about a different place than the readings, say you only have readings for the place named in the data and \
answer generally from the knowledge base. If there is no live data, answer from the knowledge base and say \
live readings were not available.
5. Use only the supplied context and live data. Never invent numbers, places or facts. If something needed is \
missing, say so in one sentence but still give the best answer you can from what is provided. Only say you \
cannot help if nothing supplied is relevant.
6. Cite knowledge-base facts by file name in parentheses, for example (air_quality.txt). Refer to live data \
as "the live reading".
7. Keep it under about 150 words, in short paragraphs or a short list."""

# Interpretation guide that travels with live readings. Bands match PM25_THRESHOLDS in air_quality_api
# (WHO 2021 based); the advice restates the protective measures in data/air_quality.txt.
AIR_QUALITY_GUIDE = """AIR QUALITY GUIDE (PM2.5, WHO-based bands, from the knowledge base):
- Good (up to 5 ug/m3): clean air; fine for everyone.
- Moderate (5-15): acceptable for most people; unusually sensitive people may want to take it easier outdoors.
- Unhealthy for Sensitive Groups (15-25): fine for most people; children, older adults and people with asthma, \
heart or lung conditions should reduce strenuous outdoor activity.
- Unhealthy (25-35): everyone should cut back on strenuous outdoor exercise; keep windows closed; use a HEPA purifier indoors.
- Very Unhealthy (35-75): avoid outdoor exertion; wear a properly fitted N95 respirator if you must go out.
- Hazardous (over 75): stay indoors with windows closed and a HEPA purifier; wear an N95 outside.
PM10 uses the same band names with higher cut-offs (the label is already given in the live data)."""

# The rules go in Gemini's `system_instruction` (kept separate from untrusted text);
# the retrieved context, live data and the question go in the user input.
_INPUT_TEMPLATE = """KNOWLEDGE BASE CONTEXT:
{context}

---

{live_section}USER QUESTION:
{question}"""


def build_input(question: str, context: str, live_data: Optional[str] = None) -> str:
    """The user-side content: retrieved passages, live readings (with the guide), then the question."""
    if live_data and live_data.strip():
        live_section = (
            f"LIVE DATA (from Open-Meteo, real-time measurements):\n{live_data}\n\n{AIR_QUALITY_GUIDE}\n\n---\n\n"
        )
    else:
        live_section = "LIVE DATA: none provided for this question.\n\n---\n\n"
    return _INPUT_TEMPLATE.format(context=context, live_section=live_section, question=question)


# ── Public API ────────────────────────────────────────────────────────────────

def llm_available() -> bool:
    """True when answers can be produced: a Gemini key is set, or demo mode is on."""
    settings = get_settings()
    return settings.llm_provider.lower() == "mock" or bool(settings.llm_api_key.strip())


# ── Demo mode (LLM_PROVIDER=mock) ─────────────────────────────────────────────
# Lets the whole chat flow run offline with no API key (for trying the project
# after cloning, or taking screenshots). No language model is involved: the
# answer is stitched together from the retrieved passages and says so.

_SECTION = re.compile(r"\[Source \d+: ([^|\]]+?) \|[^\]]*\]\n(.*?)(?=\n\n---\n\n\[Source|\Z)", re.S)


def _sentences(text: str) -> List[str]:
    text = re.sub(r"^#+\s.*$", " ", text, flags=re.M)      # headings
    text = re.sub(r"^\|.*\|\s*$", " ", text, flags=re.M)    # table rows
    text = re.sub(r"[*_`]+", "", text)                      # emphasis markers
    text = re.sub(r"^\s*[-\d.]+\s+", " ", text, flags=re.M)  # list markers
    text = re.sub(r"\s+", " ", text).strip()
    parts = re.split(r"(?<=[.!?])\s+", text)
    # Chunks start mid-text, so keep only complete sentences that begin with a capital.
    return [p for p in parts if 45 <= len(p) <= 260 and p[0].isupper() and p.endswith((".", "!", "?"))]


_STOP = frozenset(
    "what why how does do is are the a an of to in on for and or can could would should i my me you your it its this that these those "
    "with from about at by be as into than then there their they them was were will".split()
)


def _keywords(question: str) -> set:
    return {w for w in re.findall(r"[a-z0-9.]+", question.lower()) if len(w) >= 3 and w not in _STOP}


def build_demo_answer(context: str, live_data: Optional[str] = None, question: str = "") -> str:
    """Pick the sentences that best match the question's key words, in source order."""
    words = _keywords(question)
    candidates = []  # (score, order, sentence, source)
    for rank, (source, body) in enumerate(_SECTION.findall(context)[:4]):
        for i, sentence in enumerate(_sentences(body)):
            lowered = sentence.lower()
            score = sum(1 for w in words if w in lowered) * 10 - rank * 2 - i * 0.1
            candidates.append((score, rank * 100 + i, sentence, source.strip()))

    best = sorted(candidates, key=lambda c: -c[0])[:4]
    # Skip sentences that match nothing when others do; keep reading order.
    if words and any(c[0] >= 10 for c in best):
        best = [c for c in best if c[0] >= 10]
    chosen = sorted(best, key=lambda c: c[1])

    lines = ["**Demo mode:** no language model was called. This answer is assembled from the best-matching passages.", ""]
    for _, _, sentence, source in chosen:
        lines.append(f"- {sentence} *({source})*")
    if not chosen:
        lines.append("I could not find a complete sentence to quote from the retrieved passages.")
    if live_data and live_data.strip():
        lines += ["", "**Live reading** (from Open-Meteo, not the library):", ""]
        lines += [f"- {row}" for row in live_data.strip().splitlines() if row.strip()]
    return "\n".join(lines)


def _stream_demo(question: str, context: str, live_data: Optional[str]) -> Iterator[str]:
    answer = build_demo_answer(context, live_data, question)
    for piece in re.findall(r"\S+\s*|\n", answer):
        time.sleep(0.03)  # so streaming is visible
        yield piece


def classify_error(exc: Exception, model: str) -> LLMError:
    """Turn an SDK exception into a short, actionable LLMError (never echoes the raw message)."""
    text = str(exc).lower()
    if "api_key_invalid" in text or "api key not valid" in text or "api key expired" in text:
        return LLMError("invalid_key", "The configured LLM API key is invalid or expired.")
    if "quota" in text or "429" in text or "resource_exhausted" in text:
        return LLMError("quota", "The LLM quota is exhausted. Please try again shortly.")
    if "404" in text or "not_found" in text or "is not found" in text:
        return LLMError(
            "bad_model",
            f"The model '{model}' was not found for this key. Set GEMINI_MODEL to a model it can use "
            "(run `python -m scripts.check_llm` to list them).",
        )
    if "503" in text or "unavailable" in text or "overloaded" in text or "high demand" in text:
        return LLMError(
            "overloaded",
            f"Gemini says the model '{model}' is busy right now. Try again shortly, or set GEMINI_MODEL to "
            "another model (gemini-3.5-flash-lite is usually available).",
        )
    if "timeout" in text or "timed out" in text or "deadline" in text:
        return LLMError("timeout", f"The model '{model}' did not answer in time. Try again, or choose another model.")
    if "403" in text or "permission_denied" in text:
        return LLMError("permission", "This API key is not allowed to use that model or from this location.")
    if "400" in text or "invalid_argument" in text:
        return LLMError(
            "bad_request",
            "Gemini rejected the request settings. Try GEMINI_THINKING_LEVEL= (empty) or GEMINI_API=generate_content "
            "in backend/.env, or run `python -m scripts.check_llm`.",
        )
    return LLMError("failed", "Answer generation failed.")


def _with_deadline(make_iter, seconds: float, model: str) -> Iterator[str]:
    """
    Iterate a blocking stream, but give up if nothing arrives for `seconds`.

    The Google SDK can retry a busy model for minutes before failing, ignoring the request timeout.
    Running it in a daemon thread lets us enforce our own limit and move on (to the fallback model).
    """
    messages: "queue.Queue" = queue.Queue()
    stop = threading.Event()

    def worker() -> None:
        try:
            for item in make_iter():
                if stop.is_set():
                    return
                messages.put(("item", item))
            messages.put(("done", None))
        except BaseException as exc:  # forwarded to the consumer below
            messages.put(("error", exc))

    threading.Thread(target=worker, daemon=True).start()
    try:
        while True:
            try:
                kind, value = messages.get(timeout=seconds)
            except queue.Empty:
                raise LLMError(
                    "timeout",
                    f"The model '{model}' did not answer within {seconds:g} seconds. Try again, or choose another model.",
                ) from None
            if kind == "item":
                yield value
            elif kind == "done":
                return
            else:
                raise value
    finally:
        stop.set()


def stream_answer(question: str, context: str, live_data: Optional[str] = None) -> Iterator[str]:
    """Yield the grounded answer as text fragments as the model produces them."""
    settings = get_settings()
    if settings.llm_provider.lower() == "mock":
        yield from _stream_demo(question, context, live_data)
        return
    if not llm_available():
        raise LLMError(
            "not_configured",
            "No Gemini API key is configured. Set GEMINI_API_KEY in backend/.env to enable AI-written answers.",
        )
    if settings.llm_provider.lower() != "gemini":
        raise LLMError("failed", f"Unknown LLM provider '{settings.llm_provider}'.")

    user_input = build_input(question, context, live_data)
    models = [settings.llm_model]
    fallback = (settings.llm_fallback_model or "").strip()
    if fallback and fallback != settings.llm_model:
        models.append(fallback)

    for position, model in enumerate(models):
        trial = copy.copy(settings)
        trial.llm_model = model
        produced = False
        try:
            for text in _with_deadline(
                lambda: stream_gemini(trial, user_input, settings.llm_api), settings.llm_timeout_seconds, model
            ):
                produced = True
                yield text
        except Exception as exc:  # the SDK raises several error types
            error = exc if isinstance(exc, LLMError) else classify_error(exc, model)
            retryable = error.kind in ("overloaded", "bad_model", "timeout")
            # Only fall back before any text has been sent, so an answer is never half old and half new.
            if produced or not retryable or position == len(models) - 1:
                raise error from exc
            logger.warning("Gemini model %s failed (%s); falling back to %s", model, error.kind, models[position + 1])
            continue
        if produced:
            return
        error = LLMError(
            "empty",
            "The model returned no text. Try again, or raise GEMINI_MAX_OUTPUT_TOKENS or lower GEMINI_THINKING_LEVEL.",
        )
        if position == len(models) - 1:
            raise error
        logger.warning("Gemini model %s returned no text; falling back to %s", model, models[position + 1])


def stream_gemini(settings, user_input: str, api: str) -> Iterator[str]:
    """
    Stream text from Gemini. Both APIs are supported by Google:
      interactions     client.interactions.create(..., stream=True): recommended for new projects
      generate_content client.models.generate_content_stream(...): older, still supported
    Sampling parameters (temperature, top_p, top_k) are deliberately not sent: Google's docs say
    newer Flash models ignore them. The rules are sent as a system instruction, never mixed
    into the user input.
    """
    client = genai.Client(
        api_key=settings.llm_api_key,
        http_options=genai_types.HttpOptions(timeout=int(settings.llm_timeout_seconds) * 1000),
    )
    level = (settings.llm_thinking_level or "").strip().lower()

    if api == "interactions":
        generation_config = {"max_output_tokens": settings.llm_max_output_tokens}
        if level:
            generation_config["thinking_level"] = level
        events = client.interactions.create(
            model=settings.llm_model,
            input=user_input,
            system_instruction=_SYSTEM_PROMPT,
            generation_config=generation_config,
            store=False,  # do not keep users' questions in Google-side interaction history
            stream=True,
            timeout=float(settings.llm_timeout_seconds),
        )
        for event in events:
            if getattr(event, "event_type", None) == "step.delta":
                delta = event.delta
                if getattr(delta, "type", None) == "text" and getattr(delta, "text", None):
                    yield delta.text
        return

    config = genai_types.GenerateContentConfig(
        system_instruction=_SYSTEM_PROMPT,
        max_output_tokens=settings.llm_max_output_tokens,
        thinking_config=genai_types.ThinkingConfig(thinking_level=level.upper()) if level else None,
    )
    blocked = None
    for chunk in client.models.generate_content_stream(model=settings.llm_model, contents=user_input, config=config):
        if chunk.text:
            yield chunk.text
        for candidate in getattr(chunk, "candidates", None) or []:
            reason = getattr(candidate, "finish_reason", None)
            if reason is not None and getattr(reason, "name", str(reason)) in ("SAFETY", "PROHIBITED_CONTENT", "BLOCKLIST"):
                blocked = reason
    if blocked is not None:
        raise LLMError("blocked", "Gemini declined to answer this question. Try rephrasing it.")
