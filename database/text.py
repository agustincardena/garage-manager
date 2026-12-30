"""Text comparison helpers, also available as SQL functions."""

from __future__ import annotations

import unicodedata


def fold_text(value: object) -> str:
    """Text without accents or case, for searching: "Álvaro Núñez" -> "alvaro nunez".

    SQLite's NOCASE and LIKE only ignore case for ASCII letters. Registered on
    every connection as the SQL function ``fold_text``.
    """
    if value is None:
        return ""
    decomposed = unicodedata.normalize("NFKD", str(value).casefold())
    return "".join(ch for ch in decomposed if not unicodedata.combining(ch))
