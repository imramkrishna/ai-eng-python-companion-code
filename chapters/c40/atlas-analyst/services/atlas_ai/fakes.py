"""A deterministic stand-in chat model, so the whole stack runs without a key."""

import re
from typing import Any

from langchain_core.language_models import BaseChatModel
from langchain_core.messages import AIMessage, BaseMessage
from langchain_core.outputs import ChatGeneration, ChatResult

DATA_WORDS = {"average", "worst", "highest", "lowest", "mean", "how much", "which city"}
WORD = re.compile(r"[a-z0-9.]+")
SOURCE = re.compile(r"\[(\d+)\] \([^)]*\)\n(.*?)(?=\n\n\[|\Z)", re.S)


def _words(text: str) -> set[str]:
    """Lowercase words longer than three letters, with a crude plural strip."""
    return {w.rstrip("s") for w in WORD.findall(text.lower()) if len(w) > 3}


class SkeletonChatModel(BaseChatModel):
    """Plays the roles in the graph's prompts with simple, visible rules."""

    @property
    def _llm_type(self) -> str:
        return "skeleton-fake"

    def _generate(
        self, messages: list[BaseMessage], stop: Any = None, **kwargs: Any
    ) -> ChatResult:
        system, user = str(messages[0].content), str(messages[-1].content)
        if system.startswith("Classify"):
            text = self._classify(user)
        elif system.startswith("Answer the question"):
            text = self._extract(user)
        else:
            text = "OK"
        return ChatResult(generations=[ChatGeneration(message=AIMessage(text))])

    @staticmethod
    def _classify(question: str) -> str:
        q = question.lower()
        wants_data = any(w in q for w in DATA_WORDS)
        wants_docs = any(w in q for w in ("how does", "policy", "why", "what should"))
        if wants_data and wants_docs:
            return "both"
        return "data" if wants_data else "docs"

    @staticmethod
    def _extract(user: str) -> str:
        """Pick the source whose heading best matches; quote its first two lines."""
        question, _, body = user.partition("\n\nSources:\n")
        wanted = _words(question.removeprefix("Question: "))
        best_n, best_lines, best_score = "", [], 0
        for n, content in SOURCE.findall(body):
            heading, *lines = [ln.strip() for ln in content.splitlines() if ln.strip()]
            score = len(wanted & _words(heading))
            if score > best_score:
                best_n, best_lines, best_score = n, lines, score
        if best_score < 2:
            return "I don't know: the Pulse Labs documents do not cover this."
        quoted = " ".join(
            re.sub(r"^(\d+\.|-)\s+|\*\*", "", ln) for ln in best_lines[:2]
        )
        return f"{quoted} [{best_n}]"
