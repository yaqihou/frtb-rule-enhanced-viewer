from __future__ import annotations

import re
import unicodedata


def normalize_ws(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()


def clean_legal_text(text: str) -> str:
    text = re.sub(r"[▼►◄][A-Z]\d+", "", text)
    return normalize_ws(text)


def slug_part(value: str) -> str:
    value = unicodedata.normalize("NFKD", value).encode("ascii", "ignore").decode("ascii")
    value = re.sub(r"[^A-Za-z0-9]+", "-", value).strip("-").lower()
    return value or "x"


ROMAN = {
    "I": 1,
    "V": 5,
    "X": 10,
    "L": 50,
    "C": 100,
    "D": 500,
    "M": 1000,
}


def roman_to_int(value: str) -> int | None:
    value = value.strip().upper()
    if not value or any(ch not in ROMAN for ch in value):
        return None
    total = 0
    prev = 0
    for ch in reversed(value):
        current = ROMAN[ch]
        if current < prev:
            total -= current
        else:
            total += current
        prev = current
    return total


def page_name(page_number: int, suffix: str) -> str:
    return f"page-{page_number:04d}.{suffix}"
