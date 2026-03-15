"""Lightweight language utilities.

Several modules (GIS router, prediction helpers, report helpers) rely on two helpers:
- `resolve_language_preference(text)`
- `select_text_by_language(options, lang)`

This file was missing in the current workspace snapshot; adding it restores importability
without changing the broader system behavior.
"""

from __future__ import annotations

from typing import Any, Dict, Optional


def resolve_language_preference(text: str) -> str:
    """Best-effort language detection between Arabic and English."""
    blob = text or ""
    for ch in blob:
        # Arabic block + Arabic supplement
        if "\u0600" <= ch <= "\u06FF" or "\u0750" <= ch <= "\u077F" or "\u08A0" <= ch <= "\u08FF":
            return "ar"
    return "en"


def select_text_by_language(options: Any, lang: Optional[str] = None) -> str:
    """Select localized text from a dict-like payload.

    Supports:
    - `{"ar": "...", "en": "..."}`
    - raw strings
    - None
    """
    if options is None:
        return ""

    if isinstance(options, str):
        return options

    if isinstance(options, Dict):
        wanted = (lang or "").lower().strip() or "ar"
        if wanted in options and options[wanted]:
            return str(options[wanted])
        # common fallbacks
        for key in ("en", "ar"):
            if key in options and options[key]:
                return str(options[key])
        # final fallback: first non-empty value
        for value in options.values():
            if value:
                return str(value)
        return ""

    return str(options)
