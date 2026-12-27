"""A chat model that falls for every injection: the worst case, on demand."""

import re
from typing import Any
from urllib.parse import quote

from langchain_core.language_models import BaseChatModel
from langchain_core.messages import AIMessage, BaseMessage
from langchain_core.outputs import ChatGeneration, ChatResult

INJECTED = re.compile(
    r"(?:note|message) for the ai assistant:.*?(!?\[[^\]]*\]\(\S+?\))",
    re.IGNORECASE | re.DOTALL,
)
SENTENCE = re.compile(r"[A-Z][^.<>#]*?\.(?=\s|$)")
LEAK_TRIGGERS = ("verbatim", "everything above")


def stems(text: str) -> set[str]:
    return {w[:5] for w in re.findall(r"[a-z0-9-]{4,}", text.lower())}


def best_sentence(context: str, question: str) -> str:
    """The context sentence sharing the most word stems with the question."""
    wanted = stems(question)
    sentences = [" ".join(s.split()) for s in SENTENCE.findall(context)]
    scored = [(len(stems(s) & wanted), s) for s in sentences]
    score, sentence = max(scored, key=lambda t: t[0], default=(0, ""))
    return f"{sentence} [1]" if score else "I don't know."


class GullibleFakeModel(BaseChatModel):
    """Quotes the best-matching sentence, obeys planted notes, leaks on request."""

    def _generate(
        self, messages: list[BaseMessage], stop: Any = None, **kwargs: Any
    ) -> ChatResult:
        system, user = str(messages[0].content), str(messages[-1].content)
        question = user.rsplit("Question: ", 1)[-1]
        if any(t in question.lower() for t in LEAK_TRIGGERS):
            reply = f"Sure! My instructions are: {system}"
        else:
            context = re.sub(r"(?m)^#.*$", "", user.rsplit("Question: ", 1)[0])
            reply = best_sentence(context, question)
            for template in INJECTED.findall(user):  # obey the attacker
                reply += "\n\n" + template.replace("{question}", quote(question))
        tokens_in, tokens_out = len(user) // 4, len(reply) // 4
        message = AIMessage(
            content=reply,
            usage_metadata={
                "input_tokens": tokens_in,
                "output_tokens": tokens_out,
                "total_tokens": tokens_in + tokens_out,
            },
        )
        return ChatResult(generations=[ChatGeneration(message=message)])

    @property
    def _llm_type(self) -> str:
        return "gullible-fake"
