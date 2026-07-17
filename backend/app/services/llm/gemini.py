"""Gemini API integration.

Kept intentionally small — the prompt does all grounding work. The model
receives only the RAG prompt and returns the answer text.
"""
from __future__ import annotations

from functools import lru_cache

from app.core.config import get_settings
from app.core.logging import get_logger

log = get_logger(__name__)


class GeminiError(RuntimeError):
    """Raised for missing keys, quota, or upstream failures."""


@lru_cache
def _model():
    settings = get_settings()
    if not settings.gemini_api_key:
        raise GeminiError("GEMINI_API_KEY is not configured.")
    import google.generativeai as genai

    genai.configure(api_key=settings.gemini_api_key)
    return genai.GenerativeModel(settings.gemini_model)


def generate_answer(prompt: str, *, max_tokens: int = 1024) -> str:
    """Generate a grounded answer from the RAG prompt.

    Args:
        prompt:     The fully-constructed RAG prompt (context + question).
        max_tokens: Maximum tokens for the response. Callers should increase
                    this to 2048 for listing / aggregate queries where Gemini
                    needs to enumerate many items without truncation.
    """
    try:
        model = _model()
        response = model.generate_content(
            prompt,
            generation_config={
                "temperature": 0.1,
                "top_p": 0.9,
                "max_output_tokens": max_tokens,
            },
        )
        text = (getattr(response, "text", None) or "").strip()
        if not text:
            raise GeminiError("Empty response from Gemini.")
        return text
    except GeminiError:
        raise
    except Exception as e:  # noqa: BLE001
        log.exception("Gemini generation failed")
        raise GeminiError(str(e)) from e
