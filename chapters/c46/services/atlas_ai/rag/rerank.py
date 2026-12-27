"""Second-stage reranking: reorder a few dozen candidates, keep the best few."""

import json
import logging
from typing import Protocol

from langchain_core.language_models import BaseChatModel

from .retrieve import RetrievedChunk

log = logging.getLogger(__name__)


class Reranker(Protocol):
    def rerank(
        self, query: str, chunks: list[RetrievedChunk], top_n: int
    ) -> list[RetrievedChunk]: ...


class NoopReranker:
    """Keep retrieval order. The default, and the baseline to beat."""

    def rerank(
        self, query: str, chunks: list[RetrievedChunk], top_n: int
    ) -> list[RetrievedChunk]:
        return chunks[:top_n]


RERANK_PROMPT = """Rank the passages by how well they help answer the question.
Return only JSON like {{"ranking": [3, 1, 2]}}: passage numbers, best first.
Leave out passages that do not help at all.

Question: {query}

{passages}"""


class LLMReranker:
    """Listwise reranking with a (small, cheap) chat model."""

    def __init__(self, model: BaseChatModel, max_chars: int = 600) -> None:
        self.model = model
        self.max_chars = max_chars

    def rerank(
        self, query: str, chunks: list[RetrievedChunk], top_n: int
    ) -> list[RetrievedChunk]:
        passages = "\n\n".join(
            f"[{i}] {c.content[: self.max_chars]}" for i, c in enumerate(chunks, 1)
        )
        reply = self.model.invoke(RERANK_PROMPT.format(query=query, passages=passages))
        picked: dict[int, RetrievedChunk] = {}  # chunk id -> chunk, in rank order
        try:
            for number in json.loads(str(reply.content))["ranking"]:
                if 1 <= int(number) <= len(chunks):
                    chunk = chunks[int(number) - 1]
                    picked.setdefault(chunk.id, chunk)
        except (ValueError, KeyError, TypeError) as exc:
            # A reranker must never break answering: fall back to retrieval order.
            log.warning("reranker output unusable (%s); kept order", exc)
            return chunks[:top_n]
        return list(picked.values())[:top_n]


class CrossEncoderReranker:
    """Pointwise reranking: a cross-encoder reads query and passage together."""

    def __init__(
        self,
        model_name: str = "cross-encoder/ms-marco-MiniLM-L6-v2",
        *,
        max_length: int = 512,
        batch_size: int = 32,
        device: str | None = None,
    ) -> None:
        # Imported here so the service starts (and tests run) without torch.
        from sentence_transformers import CrossEncoder

        self.model = CrossEncoder(model_name, max_length=max_length, device=device)
        self.batch_size = batch_size

    def scores(self, query: str, chunks: list[RetrievedChunk]) -> list[float]:
        pairs = [(query, c.content) for c in chunks]
        raw = self.model.predict(pairs, batch_size=self.batch_size)
        return [float(s) for s in raw]

    def rerank(
        self, query: str, chunks: list[RetrievedChunk], top_n: int
    ) -> list[RetrievedChunk]:
        if not chunks:
            return []
        scored = zip(self.scores(query, chunks), range(len(chunks)), chunks)
        # Sort by score, then by first-stage position so ties keep retrieval order.
        ranked = sorted(scored, key=lambda t: (-t[0], t[1]))
        return [chunk for _, _, chunk in ranked[:top_n]]
