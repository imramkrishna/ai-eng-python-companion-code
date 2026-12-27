"""Offline stand-ins for the embedding model and the chat model."""

import re
from collections.abc import Iterator
from typing import Any

from langchain_core.embeddings import Embeddings
from langchain_core.language_models import BaseChatModel
from langchain_core.messages import AIMessage, AIMessageChunk, BaseMessage
from langchain_core.outputs import ChatGeneration, ChatGenerationChunk, ChatResult
from sklearn.feature_extraction.text import ENGLISH_STOP_WORDS, HashingVectorizer

WORD = re.compile(r"[a-z0-9][a-z0-9_.:,–-]*[a-z0-9]|[a-z0-9]")


def terms(text: str) -> list[str]:
    """Lowercase words minus stop words, with a crude plural strip."""
    words = WORD.findall(text.lower())
    return [w.removesuffix("s") for w in words if w not in ENGLISH_STOP_WORDS]


class HashingEmbeddings(Embeddings):
    """Bag-of-words vectors hashed into 1536 dims: lexical, but deterministic."""

    def __init__(self, dims: int = 1536) -> None:
        self._vectorizer = HashingVectorizer(
            n_features=dims, analyzer=terms, alternate_sign=False, norm="l2"
        )

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        return self._vectorizer.transform(texts).toarray().tolist()

    def embed_query(self, text: str) -> list[float]:
        return self.embed_documents([text])[0]


class ExtractiveFakeChatModel(BaseChatModel):
    """Answers by quoting the source sentence that best overlaps the question.

    It obeys the Atlas prompt contract (numbered sources, [n] citations,
    "I don't know" when nothing fits) without calling any provider.
    """

    min_overlap: int = 2

    @property
    def _llm_type(self) -> str:
        return "extractive-fake"

    def _reply(self, messages: list[BaseMessage]) -> str:
        prompt = str(messages[-1].content)
        sources, _, question = prompt.rpartition("Question:")
        wanted = set(terms(question))
        best: tuple[int, str, str] = (0, "", "")
        for n, body in re.findall(
            r"^\[(\d+)\][^\n]*\n(.*?)(?=^\[\d+\]|\Z)",
            sources,
            flags=re.MULTILINE | re.DOTALL,
        ):
            body = body.split("\n\n", 1)[-1]  # skip the "Doc > Section" breadcrumb
            for sentence in re.split(r"(?<=[.!?])\s+|\n+", body):
                score = len(wanted & set(terms(sentence)))
                if score > best[0]:
                    best = (score, sentence.replace("**", "").strip(" -|#"), n)
        unseen = wanted - set(terms(sources))  # asked about, never mentioned
        if best[0] < self.min_overlap or unseen:
            return "I don't know based on the documents I can see."
        return f"{best[1].rstrip('.')} [{best[2]}]."

    def _generate(self, messages, stop=None, run_manager=None, **kw: Any):
        message = AIMessage(content=self._reply(messages))
        return ChatResult(generations=[ChatGeneration(message=message)])

    def _stream(
        self, messages, stop=None, run_manager=None, **kw: Any
    ) -> Iterator[ChatGenerationChunk]:
        for piece in re.findall(r"\S+\s*", self._reply(messages)):
            yield ChatGenerationChunk(message=AIMessageChunk(content=piece))
