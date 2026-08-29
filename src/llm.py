"""
src/llm.py

LLM integration module — isolated so the provider can be swapped easily.

Default provider : Google Gemini (google-genai SDK)
Configuration    : LLM_API_KEY and LLM_MODEL environment variables

The prompt enforces grounded answering:
  - Answer using only the supplied knowledge-base context
  - Clearly distinguish knowledge-base facts from live API measurements
  - State explicitly when context is insufficient
"""

import os
from typing import Optional

from dotenv import load_dotenv

load_dotenv()

# ── Configuration ────────────────────────────────────────────────────────────

LLM_API_KEY  = os.getenv("LLM_API_KEY", "")
LLM_MODEL    = os.getenv("LLM_MODEL", "gemini-3.6-flash")
LLM_PROVIDER = os.getenv("LLM_PROVIDER", "gemini")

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


# ── Provider: Gemini ─────────────────────────────────────────────────────────

def _generate_with_gemini(prompt: str) -> str:
    """Call the Google Gemini API and return the response text."""
    try:
        from google import genai
        from google.genai import types as genai_types
    except ImportError:
        return (
            "Error: The `google-genai` package is not installed. "
            "Run: pip install google-genai"
        )

    if not LLM_API_KEY:
        return (
            "⚠️ LLM API key not configured.\n\n"
            "The RAG retrieval system retrieved relevant context (shown below), "
            "but LLM answer generation requires an API key.\n\n"
            "To enable AI-generated answers:\n"
            "1. Copy `.env.example` to `.env`\n"
            "2. Add your Gemini API key: `LLM_API_KEY=your_key_here`\n"
            "3. Restart the application\n\n"
            "Get a free API key at: https://aistudio.google.com/app/apikey"
        )

    try:
        client = genai.Client(api_key=LLM_API_KEY)
        response = client.models.generate_content(
            model=LLM_MODEL,
            contents=prompt,
            config=genai_types.GenerateContentConfig(
                temperature=0.2,        # low temperature for factual answers
                max_output_tokens=1024,
            ),
        )
        return response.text.strip()

    except Exception as exc:
        error_str = str(exc)
        if "API_KEY_INVALID" in error_str or "invalid" in error_str.lower():
            return (
                "⚠️ The provided LLM API key is invalid or expired.\n"
                "Please check LLM_API_KEY in your .env file."
            )
        if "quota" in error_str.lower() or "429" in error_str:
            return (
                "⚠️ API quota exceeded. Please wait and try again, "
                "or check your Gemini API usage limits."
            )
        return f"⚠️ LLM generation failed: {error_str}"


# ── Public API ────────────────────────────────────────────────────────────────

def generate_answer(
    question: str,
    context: str,
    live_data: Optional[str] = None,
) -> str:
    """
    Generate a grounded answer using the configured LLM provider.

    Parameters
    ----------
    question  : str           — user question
    context   : str           — retrieved knowledge-base context
    live_data : str, optional — formatted live API measurements to include

    Returns
    -------
    str — LLM-generated answer, or an error/fallback message
    """
    if not question or not question.strip():
        return "Please provide a question."

    prompt = _build_prompt(question, context, live_data)

    if LLM_PROVIDER.lower() == "gemini":
        return _generate_with_gemini(prompt)

    return (
        f"⚠️ Unknown LLM provider '{LLM_PROVIDER}'. "
        "Set LLM_PROVIDER=gemini in your .env file."
    )


def is_api_key_configured() -> bool:
    """Return True if an LLM API key is present in the environment."""
    return bool(LLM_API_KEY and LLM_API_KEY.strip())
