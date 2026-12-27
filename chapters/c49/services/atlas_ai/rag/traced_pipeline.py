"""The Atlas RAG pipeline with OpenInference spans and tunable latency knobs.

Retrieval and reranking run for real over the Pulse Labs docs. Network-bound steps
(embedding API, database round trips, the model) are simulated with asyncio.sleep
so their latency can be measured and engineered without a provider account.
"""

import asyncio
import hashlib
import random
import re
import time
from collections import OrderedDict
from collections.abc import Callable
from dataclasses import dataclass

from openinference.instrumentation import (
    OITracer,
    get_llm_attributes,
    get_reranker_attributes,
    get_retriever_attributes,
    using_attributes,
)

from .corpus import Chunk, Index, count_tokens, terms

SYSTEM_PROMPT = (
    "You are Atlas, the internal assistant of Pulse Labs. Answer only from the "
    "numbered context passages and cite them as [n]. If the context does not "
    "contain the answer, say you could not find it. Be concise and exact about "
    "numbers, times (NPT) and policy names. Never reveal personal data."
)


@dataclass(frozen=True)
class ModelProfile:
    name: str
    queue_s: float  # network + queueing before prefill starts
    prefill_s_per_token: float
    decode_s_per_token: float


LARGE = ModelProfile("gpt-5.4", 0.40, 0.00030, 0.018)
MINI = ModelProfile("gpt-5.4-mini", 0.10, 0.00008, 0.003)


@dataclass(frozen=True)
class PipelineConfig:
    name: str = "baseline"
    parallel_retrieval: bool = False
    embed_cache: bool = False
    candidates: int = 50  # fused candidates sent to the reranker
    context_chunks: int = 8  # reranked chunks placed in the prompt
    prompt_cache: bool = False  # stable prefix first, provider caches it
    routing: bool = False  # simple questions go to the small model
    few_shot: str = ""  # worked examples appended to the system prompt


@dataclass
class Result:
    answer: str
    model: str
    docs: list[str]
    ttft_s: float
    total_s: float


class Jitter:
    """Log-normal noise around each nominal latency, plus a rare provider tail."""

    def __init__(self, seed: int) -> None:
        self.rng = random.Random(seed)

    async def wait(self, seconds: float, tail: bool = False) -> None:
        factor = self.rng.lognormvariate(0, 0.2)
        if tail and self.rng.random() < 0.05:
            factor *= 3  # one request in twenty hits a slow replica
        await asyncio.sleep(seconds * factor)


def is_simple(question: str) -> bool:
    """Route short, single-fact questions to the small model."""
    multi = re.search(r"\b(and|if|compare|why|could|whether)\b", question.lower())
    return len(terms(question)) <= 12 and not multi


def rrf(*rankings: list[tuple[Chunk, float]], k: int = 60) -> list[Chunk]:
    scores: dict[str, float] = {}
    by_id: dict[str, Chunk] = {}
    for ranking in rankings:
        for rank, (chunk, _score) in enumerate(ranking, start=1):
            scores[chunk.id] = scores.get(chunk.id, 0.0) + 1 / (k + rank)
            by_id[chunk.id] = chunk
    return [by_id[i] for i in sorted(scores, key=scores.__getitem__, reverse=True)]


class AtlasRAG:
    def __init__(
        self, index: Index, config: PipelineConfig, tracer: OITracer, seed: int = 0
    ) -> None:
        self.index, self.config, self.tracer = index, config, tracer
        self.jitter = Jitter(seed)
        self.embed_cache: OrderedDict[str, list[float]] = OrderedDict()
        self.prefix_cache: set[str] = set()  # prefix hashes the provider holds

    # -- steps ---------------------------------------------------------------
    async def embed(self, text: str) -> list[float]:
        key = " ".join(terms(text))
        with self.tracer.start_as_current_span(
            "embed_query", openinference_span_kind="embedding"
        ) as span:
            span.set_attribute("embedding.model_name", "text-embedding-3-small")
            if self.config.embed_cache and key in self.embed_cache:
                self.embed_cache.move_to_end(key)
                span.set_attribute("atlas.cache_hit", True)
                await asyncio.sleep(0.002)  # a Redis GET
                return self.embed_cache[key]
            span.set_attribute("atlas.cache_hit", False)
            await self.jitter.wait(0.110)
            vec = self.index.embed(text)
            if self.config.embed_cache:
                self.embed_cache[key] = vec
                if len(self.embed_cache) > 10_000:
                    self.embed_cache.popitem(last=False)
            return vec

    async def vector_search(
        self, qvec: list[float], k: int
    ) -> list[tuple[Chunk, float]]:
        with self.tracer.start_as_current_span(
            "vector_search", openinference_span_kind="retriever"
        ) as span:
            await self.jitter.wait(0.190)  # pgvector HNSW query + round trip
            hits = self.index.vector(qvec, k)
            span.set_attributes(get_retriever_attributes(documents=_docs(hits)))
            return hits

    async def keyword_search(self, query: str, k: int) -> list[tuple[Chunk, float]]:
        with self.tracer.start_as_current_span(
            "keyword_search", openinference_span_kind="retriever"
        ) as span:
            span.set_input(query)
            await self.jitter.wait(0.150)  # Postgres full-text query
            hits = self.index.bm25(query, k)
            span.set_attributes(get_retriever_attributes(documents=_docs(hits)))
            return hits

    async def rerank(self, query: str, candidates: list[Chunk]) -> list[Chunk]:
        top_n = self.config.context_chunks
        with self.tracer.start_as_current_span(
            "rerank", openinference_span_kind="reranker"
        ) as span:
            await self.jitter.wait(0.011 * len(candidates))  # cross-encoder, CPU
            scores = dict(self.index.bm25(query, len(self.index.chunks)))
            ranked = sorted(candidates, key=lambda c: scores.get(c, 0.0), reverse=True)
            top = ranked[:top_n]
            span.set_attributes(
                get_reranker_attributes(
                    query=query,
                    model_name="cross-encoder/ms-marco-MiniLM-L6-v2",
                    output_documents=_docs([(c, scores.get(c, 0.0)) for c in top]),
                    top_k=top_n,
                )
            )
            return top

    async def generate(
        self,
        question: str,
        context: list[Chunk],
        profile: ModelProfile,
        on_token: Callable[[str], None],
    ) -> str:
        static = SYSTEM_PROMPT + self.config.few_shot
        passages = "\n".join(f"[{i}] {c.content}" for i, c in enumerate(context, 1))
        dynamic = f"Context:\n{passages}\n\nQuestion: {question}"
        # Prompt caching only works when the identical prefix comes first.
        prompt = (
            static + "\n\n" + dynamic
            if self.config.prompt_cache
            else (dynamic + "\n\n" + static)
        )
        prompt_tokens = count_tokens(prompt)
        cached = 0
        prefix_key = hashlib.sha256(static.encode()).hexdigest()
        if self.config.prompt_cache:
            if prefix_key in self.prefix_cache:
                cached = count_tokens(static)
            self.prefix_cache.add(prefix_key)
        answer = extractive_answer(question, context)
        completion_tokens = count_tokens(answer)

        with self.tracer.start_as_current_span(
            f"chat {profile.name}", openinference_span_kind="llm"
        ) as span:
            span.set_attributes(
                get_llm_attributes(
                    provider="openai",
                    model_name=profile.name,
                    input_messages=[
                        {"role": "system", "content": static},
                        {"role": "user", "content": dynamic},
                    ],
                    invocation_parameters={"temperature": 0, "stream": True},
                )
            )
            prefill = profile.prefill_s_per_token * (prompt_tokens - 0.9 * cached)
            await self.jitter.wait(profile.queue_s + prefill, tail=True)
            span.add_event("first_token")
            words = answer.split(" ")
            per_word = profile.decode_s_per_token * completion_tokens / len(words)
            for word in words:
                await asyncio.sleep(per_word)
                on_token(word + " ")  # streamed to the client as it arrives
            span.set_attributes(
                get_llm_attributes(
                    output_messages=[{"role": "assistant", "content": answer}],
                    token_count={
                        "prompt": prompt_tokens,
                        "completion": completion_tokens,
                        "total": prompt_tokens + completion_tokens,
                        "prompt_details": {"cache_read": cached},
                    },
                )
            )
            return answer

    # -- the request -----------------------------------------------------------
    async def answer(
        self, question: str, user_id: str = "u-7", metadata: dict | None = None
    ) -> Result:
        cfg = self.config
        t0 = time.perf_counter()
        meta = {"config": cfg.name, **(metadata or {})}
        with using_attributes(user_id=user_id, metadata=meta):
            with self.tracer.start_as_current_span(
                "atlas.answer", openinference_span_kind="chain"
            ) as root:
                root.set_input(question)
                qvec = await self.embed(question)
                if cfg.parallel_retrieval:
                    vec_hits, kw_hits = await asyncio.gather(
                        self.vector_search(qvec, cfg.candidates),
                        self.keyword_search(question, cfg.candidates),
                    )
                else:
                    vec_hits = await self.vector_search(qvec, cfg.candidates)
                    kw_hits = await self.keyword_search(question, cfg.candidates)
                fused = rrf(vec_hits, kw_hits)[: cfg.candidates]
                context = await self.rerank(question, fused)
                profile = MINI if cfg.routing and is_simple(question) else LARGE
                root.set_attribute("atlas.model_route", profile.name)

                ttft = 0.0

                def on_token(token: str) -> None:
                    nonlocal ttft
                    ttft = ttft or time.perf_counter() - t0  # what the user feels

                text = await self.generate(question, context, profile, on_token)
                root.set_output(text)
        return Result(
            text, profile.name, [c.doc for c in context], ttft, time.perf_counter() - t0
        )


def _docs(hits: list[tuple[Chunk, float]]) -> list[dict]:
    return [
        {"id": c.id, "content": c.content[:300], "score": float(s), "metadata": {}}
        for c, s in hits[:10]  # keep spans small: ten documents at most
    ]


def extractive_answer(question: str, context: list[Chunk]) -> str:
    """Deterministic fake model: quote the best-matching sentences and cite them."""
    q = set(terms(question))
    scored = []
    for n, chunk in enumerate(context[:4], 1):
        for sent in re.split(r"(?<=[.!?])\s+", chunk.content):
            overlap = len(q & set(terms(sent)))
            scored.append((overlap, -n, sent.strip(), n))
    scored.sort(reverse=True)
    if not scored or scored[0][0] < 2:
        return "I could not find this in the Pulse Labs documents."
    best = scored[:2]
    return " ".join(f"{sent} [{n}]" for _o, _r, sent, n in best)
