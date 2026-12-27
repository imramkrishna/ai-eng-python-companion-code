"""Compare the tools an agent called with the tools it was expected to call."""

from collections import Counter
from typing import Literal

Mode = Literal["strict", "unordered", "subset", "superset"]


def tool_names(messages: list[dict]) -> list[str]:
    """Tool names, in call order, from OpenAI-style chat messages."""
    return [
        call["function"]["name"]
        for msg in messages
        if msg.get("role") == "assistant"
        for call in msg.get("tool_calls") or []
    ]


def trajectory_match(actual: list[str], expected: list[str], mode: Mode) -> bool:
    got, want = Counter(actual), Counter(expected)
    match mode:
        case "strict":  # same calls, same order
            return actual == expected
        case "unordered":  # same calls (with counts), any order
            return got == want
        case "subset":  # agent did nothing beyond what was expected
            return got <= want
        case "superset":  # agent did at least what was expected
            return got >= want
    raise ValueError(f"unknown mode {mode!r}")
