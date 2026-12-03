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

import re
import time
from typing import Iterator, List, Optional

from google import genai
from google.genai import types as genai_types

from app.core.config import get_settings


class LLMError(Exception):
    """Raised when answer generation fails. `kind` is one of: not_configured,
    invalid_key, quota, failed."""

    def __init__(self, kind: str, message: str):
        super().__init__(message)
        self.kind = kind
        self.message = message


# ── Prompt template ──────────────────────────────────────────────────────────

_SYSTEM_PROMPT = """You are an environmental science assistant that answers questions \
using ONLY the provided knowledge-base context.

Rules you must follow:
1. Base your answer exclusively on the CONTEXT section below.
2. If the context does not contain enough information to answer the question, \
say: "The available knowledge base does not contain sufficient information to \
answer this question fully."
3. Do NOT invent facts, statistics, or details not present in the context.
4. If live environmental measurements are provided (LIVE DATA section), \
reference them explicitly and make clear they come from real-time API data, \
NOT from the knowledge base.
5. Keep the answer educational, concise, and accurate.
6. Cite the source filenames mentioned in the context where relevant."""

_PROMPT_TEMPLATE = """{system}

---

CONTEXT (from knowledge base):
{context}

---

{live_section}

USER QUESTION:
{question}

---

ANSWER:"""


def _build_prompt(question: str, context: str, live_data: Optional[str] = None) -> str:
    """Assemble the full prompt string."""
    if live_data and live_data.strip():
        live_section = f"LIVE DATA (from Open-Meteo API — real-time measurements):\n{live_data}\n---\n"
    else:
        live_section = ""

    return _PROMPT_TEMPLATE.format(
        system=_SYSTEM_PROMPT,
        context=context,
        live_section=live_section,
        question=question,
    )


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
            f"The model '{model}' was not found for this key. Set LLM_MODEL to a model it can use "
            "(run `python -m scripts.check_llm` to list them).",
        )
    if "403" in text or "permission_denied" in text:
        return LLMError("permission", "This API key is not allowed to use that model or from this location.")
    return LLMError("failed", "Answer generation failed.")


def stream_answer(question: str, context: str, live_data: Optional[str] = None) -> Iterator[str]:
    """Yield the grounded answer as text fragments as the model produces them."""
    settings = get_settings()
    if settings.llm_provider.lower() == "mock":
        yield from _stream_demo(question, context, live_data)
        return
    if not llm_available():
        raise LLMError(
            "not_configured",
            "No LLM API key is configured. Set LLM_API_KEY to enable AI-written answers.",
        )
    if settings.llm_provider.lower() != "gemini":
        raise LLMError("failed", f"Unknown LLM provider '{settings.llm_provider}'.")

    prompt = _build_prompt(question, context, live_data)
    produced = False
    try:
        client = genai.Client(api_key=settings.llm_api_key)
        stream = client.models.generate_content_stream(
            model=settings.llm_model,
            contents=prompt,
            config=genai_types.GenerateContentConfig(
                temperature=0.2,  # low temperature for factual answers
                max_output_tokens=settings.llm_max_output_tokens,
            ),
        )
        for chunk in stream:
            if chunk.text:
                produced = True
                yield chunk.text
    except Exception as exc:  # the SDK raises several error types
        raise classify_error(exc, settings.llm_model) from exc
    if not produced:
        raise LLMError(
            "empty",
            "The model returned no text. Try again, or raise LLM_MAX_OUTPUT_TOKENS.",
        )
