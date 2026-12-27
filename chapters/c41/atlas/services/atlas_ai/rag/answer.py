"""Answer a question from retrieved chunks, keeping only valid citations."""

import re
from dataclasses import dataclass

from langchain_core.language_models import BaseChatModel
from langchain_core.messages import BaseMessage, HumanMessage, SystemMessage

ABSTAIN = "I could not find this in your documents."
SYSTEM = (
    "Answer only from the numbered sources. Cite them like [1]. "
    f"If the sources do not contain the answer, reply exactly: {ABSTAIN}"
)


@dataclass(frozen=True)
class RetrievedChunk:
    source: str
    content: str


@dataclass(frozen=True)
class Answer:
    text: str
    citations: list[str]  # source file names, in citation order


def build_messages(question: str, chunks: list[RetrievedChunk]) -> list[BaseMessage]:
    sources = "\n\n".join(
        f"[{n}] ({c.source})\n{c.content}" for n, c in enumerate(chunks, start=1)
    )
    prompt = f"Sources:\n{sources}\n\nQuestion: {question}"
    return [SystemMessage(SYSTEM), HumanMessage(prompt)]


def extract_citations(text: str, chunks: list[RetrievedChunk]) -> list[str]:
    """Map [n] markers to sources, dropping numbers the model invented."""
    seen: list[str] = []
    for match in re.finditer(r"\[(\d+)\]", text):
        n = int(match.group(1))
        if 1 <= n <= len(chunks) and chunks[n - 1].source not in seen:
            seen.append(chunks[n - 1].source)
    return seen


def answer_from_chunks(
    question: str, chunks: list[RetrievedChunk], model: BaseChatModel
) -> Answer:
    if not chunks:  # nothing retrieved: do not even ask the model
        return Answer(ABSTAIN, [])
    reply = model.invoke(build_messages(question, chunks))
    text = reply.text.strip()
    return Answer(text, extract_citations(text, chunks))
