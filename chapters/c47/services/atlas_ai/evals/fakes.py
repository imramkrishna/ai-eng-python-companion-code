"""Offline stand-ins for model-backed evaluators (tests and examples only)."""

import re

from langchain_core.prompt_values import ChatPromptValue
from langchain_core.runnables import Runnable, RunnableLambda

from .generation import CITATION
from .judge import PROMPT, Verdict

NUMBER = re.compile(r"\d+(?:[.,]\d+)*")


def _section(text: str, tag: str) -> str:
    match = re.search(rf"<{tag}>(.*?)</{tag}>", text, re.DOTALL)
    return match.group(1) if match else ""


def number_check_judge(prompt: ChatPromptValue) -> Verdict:
    """A cheap judge: a claim is unsupported if its numbers are not in context."""
    human = prompt.to_messages()[-1].content
    context = _section(human, "context")
    answer = CITATION.sub("", _section(human, "answer"))  # [1] is not a claim
    numbers = NUMBER.findall(answer)
    unsupported = [n for n in numbers if n not in NUMBER.findall(context)]
    if not unsupported:
        label = "grounded"
    elif len(unsupported) < len(numbers):
        label = "partial"
    else:
        label = "ungrounded"
    return Verdict(
        unsupported_claims=unsupported,
        reasoning=f"{len(unsupported)} of {len(numbers)} numbers not in context",
        label=label,
    )


def fake_judge() -> Runnable:
    """Same input and output types as make_judge(model), no network."""
    return PROMPT | RunnableLambda(number_check_judge)
