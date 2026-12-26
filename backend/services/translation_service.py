"""Lightweight language detection without brittle third-party HTTP translators.

Malayalam and English generation is handled natively by the Gemini LLM prompt,
eliminating `deep-translator` HTTP 429 rate-limit failures.
"""

import re

_MALAYALAM_RANGE_RE = re.compile(r"[\u0D00-\u0D7F]")


def detect_language(text: str) -> str:
    """Detect whether text is primarily Malayalam or English using Unicode script checks."""
    if not text or not text.strip():
        return "English"

    if _MALAYALAM_RANGE_RE.search(text):
        return "Malayalam"

    try:
        from langdetect import detect

        if detect(text) == "ml":
            return "Malayalam"
    except Exception:
        pass

    return "English"


def normalize_language(language: str | None) -> str:
    """Normalize language aliases to 'Malayalam' or 'English'."""
    if language and language.strip().lower() in {"ml", "malayalam", "മലയാളം"}:
        return "Malayalam"
    return "English"
