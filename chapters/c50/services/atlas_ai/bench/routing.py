"""Route each request to a model that is allowed to see its data."""

import re
from dataclasses import dataclass
from enum import IntEnum


class DataClass(IntEnum):  # ordered: a higher class is more sensitive
    PUBLIC = 0
    INTERNAL = 1
    CONFIDENTIAL = 2
    RESTRICTED = 3


@dataclass(frozen=True)
class Route:
    model: str  # a "provider:model" id for Chapter 27's get_chat_model()
    max_class: DataClass  # the most sensitive data this route may receive
    residency: str  # where inference runs


ROUTES = [  # cheapest acceptable first
    Route("openai:gpt-5.4-mini", DataClass.INTERNAL, "provider region"),
    Route("ollama:qwen3:8b", DataClass.RESTRICTED, "Kathmandu office"),
]

# Cheap tripwires for data that must never leave: they upgrade the class.
PATTERNS = {
    DataClass.RESTRICTED: [
        re.compile(r"\b(salary|salaries|password|citizenship no)\b", re.I),
        re.compile(r"\bsk-[A-Za-z0-9]{20,}\b"),  # an API key pasted into a prompt
    ],
    DataClass.CONFIDENTIAL: [
        re.compile(r"\b[\w.+-]+@[\w-]+\.[\w.]+\b"),  # e-mail address
        re.compile(r"\b(?:\+977[- ]?)?9[78]\d{8}\b"),  # Nepali mobile number
    ],
}


def classify(text: str, declared: DataClass) -> DataClass:
    """The declared class of the source documents, raised by any tripwire."""
    found = declared
    for level, patterns in PATTERNS.items():
        if level > found and any(p.search(text) for p in patterns):
            found = level
    return found


def choose_route(text: str, declared: DataClass) -> tuple[Route, DataClass]:
    level = classify(text, declared)
    for route in ROUTES:
        if level <= route.max_class:
            return route, level
    raise PermissionError(f"no approved model may process {level.name} data")
