from __future__ import annotations

import re
import unicodedata


def normalize_ws(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()


def clean_legal_text(text: str) -> str:
    text = re.sub(r"[▼►◄][A-Z]\d+", "", text)
    return normalize_ws(text)


def clean_render_text(text: str) -> str:
    lines = []
    for line in text.splitlines():
        is_marker_only = bool(re.fullmatch(r"\s*[▼►◄][A-Z]\d+\s*", line))
        cleaned = re.sub(r"[▼►◄][A-Z]\d+", "", line).strip()
        if is_marker_only:
            continue
        if cleaned:
            lines.append(normalize_ws(cleaned))
        elif lines and lines[-1] != "":
            lines.append("")
    return "\n".join(lines).strip()


def is_page_header_footer(text: str) -> bool:
    text = normalize_ws(text)
    return bool(re.match(r"^\d{5}R\d{4}\s+—\s+[A-Z]{2}\s+—\s+\d{2}\.\d{2}\.\d{4}\s+—\s+\d{3}\.\d{3}\s+—\s+\d+$", text))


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
