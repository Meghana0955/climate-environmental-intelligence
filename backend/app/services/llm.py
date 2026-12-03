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

from typing import Iterator, Optional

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

def is_api_key_configured() -> bool:
    return bool(get_settings().llm_api_key.strip())


def stream_answer(question: str, context: str, live_data: Optional[str] = None) -> Iterator[str]:
    """Yield the grounded answer as text fragments as the model produces them."""
    settings = get_settings()
    if not is_api_key_configured():
        raise LLMError(
            "not_configured",
            "No LLM API key is configured. Set LLM_API_KEY to enable AI-written answers.",
        )
    if settings.llm_provider.lower() != "gemini":
        raise LLMError("failed", f"Unknown LLM provider '{settings.llm_provider}'.")

    prompt = _build_prompt(question, context, live_data)
    try:
        client = genai.Client(api_key=settings.llm_api_key)
        stream = client.models.generate_content_stream(
            model=settings.llm_model,
            contents=prompt,
            config=genai_types.GenerateContentConfig(
                temperature=0.2,  # low temperature for factual answers
                max_output_tokens=1024,
            ),
        )
        for chunk in stream:
            if chunk.text:
                yield chunk.text
    except Exception as exc:  # the SDK raises several error types
        text = str(exc).lower()
        if "api_key_invalid" in text or "api key not valid" in text:
            raise LLMError("invalid_key", "The configured LLM API key is invalid or expired.") from exc
        if "quota" in text or "429" in text or "resource_exhausted" in text:
            raise LLMError("quota", "The LLM quota is exhausted. Please try again shortly.") from exc
        raise LLMError("failed", "Answer generation failed.") from exc
