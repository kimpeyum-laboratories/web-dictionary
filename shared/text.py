"""Utilidades de normalización de texto para español y mapudungun."""

import unicodedata

_DIACRITICS_TO_STRIP = frozenset({"\u0300", "\u0301", "\u0302", "\u0308"})


def normalize_text(value: str) -> str:
    """Normaliza texto eliminando tildes y diéresis y preservando la ñ."""
    if not value:
        return ""
    decomposed = unicodedata.normalize("NFD", value.strip())
    filtered = "".join(
        ch for ch in decomposed if ch not in _DIACRITICS_TO_STRIP
    )
    return unicodedata.normalize("NFC", filtered).casefold()
