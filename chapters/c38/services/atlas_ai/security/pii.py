"""Regex-based detection and redaction of personal data and secrets."""

import re

PATTERNS: dict[str, re.Pattern[str]] = {
    "EMAIL": re.compile(r"\b[\w.+-]+@[\w-]+(?:\.[\w-]+)+\b"),
    # Nepali mobile numbers: optional +977, then 97x/98x and 7 more digits
    "PHONE_NP": re.compile(r"(?<!\d)(?:\+977[- ]?)?9[78]\d{8}(?!\d)"),
    "API_KEY": re.compile(r"\b(?:pk_(?:live|test)_|sk-)[A-Za-z0-9_-]{16,}\b"),
    "CARD": re.compile(r"(?<!\d)(?:\d[ -]?){13,19}(?!\d)"),
}


def luhn_ok(number: str) -> bool:
    """True if the digits pass the Luhn checksum used by payment cards."""
    digits = [int(d) for d in number if d.isdigit()][::-1]
    total = sum(digits[0::2])
    total += sum(sum(divmod(2 * d, 10)) for d in digits[1::2])
    return total % 10 == 0


def find_pii(text: str) -> list[tuple[int, int, str]]:
    """(start, end, kind) for every finding, left to right."""
    found = []
    for kind, pattern in PATTERNS.items():
        for m in pattern.finditer(text):
            if kind == "CARD" and not luhn_ok(m.group()):
                continue  # 16 random digits are usually not a card
            found.append((m.start(), m.end(), kind))
    return sorted(found)


def redact(text: str) -> tuple[str, list[str]]:
    """Replace each finding with a [KIND] placeholder; return text and kinds."""
    out, last, kinds = [], 0, []
    for start, end, kind in find_pii(text):
        if start < last:
            continue  # overlaps an earlier finding
        out.append(text[last:start] + f"[{kind}]")
        kinds.append(kind)
        last = end
    out.append(text[last:])
    return "".join(out), kinds
