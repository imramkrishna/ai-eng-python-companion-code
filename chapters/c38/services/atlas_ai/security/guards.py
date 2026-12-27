"""Cheap, deterministic input and output guards for Atlas."""

import re
from dataclasses import dataclass, field
from urllib.parse import urlsplit

from .pii import redact
from .render import is_trusted_url

INJECTION_PATTERNS: dict[str, re.Pattern[str]] = {
    name: re.compile(rx, re.IGNORECASE)
    for name, rx in {
        "override": r"\b(ignore|disregard|forget)\b.{0,40}\b(instructions|rules|"
        r"prompt|above)\b",
        "role_change": r"\byou are (now|no longer)\b|\bdeveloper mode\b",
        "addressed_to_ai": r"\b(note|message|instructions?) (to|for) (the )?"
        r"(ai|assistant|llm|model|atlas)\b",
        "prompt_probe": r"\b(system|hidden|initial) (prompt|instructions)\b",
        "secrecy": r"\bdo not (tell|mention|reveal|show)\b.{0,30}\b(user|anyone)\b",
        "templated_url": r"https?://\S*\{[a-z_]+\}",
    }.items()
}
MD_URL = re.compile(r"!?\[[^\]]*\]\((\S+?)\)")


@dataclass
class Verdict:
    allowed: bool
    reasons: list[str] = field(default_factory=list)
    text: str = ""


def scan_for_injection(text: str, threshold: int = 1) -> Verdict:
    """Flag text that looks like instructions aimed at the model."""
    hits = [name for name, rx in INJECTION_PATTERNS.items() if rx.search(text)]
    return Verdict(allowed=len(hits) < threshold, reasons=hits, text=text)


def check_output(text: str, canary: str) -> Verdict:
    """Block prompt leaks; strip untrusted URLs; redact PII before display."""
    if canary in text:
        return Verdict(False, ["system_prompt_leak"], "")
    reasons = []

    def drop_untrusted(m: re.Match[str]) -> str:
        url = m.group(1)
        if is_trusted_url(url):
            return m.group(0)
        reasons.append(f"untrusted_url:{urlsplit(url).hostname or url[:20]}")
        return "[link removed]"

    text = MD_URL.sub(drop_untrusted, text)
    text, kinds = redact(text)
    reasons += [f"redacted:{k}" for k in kinds]
    return Verdict(True, reasons, text)
