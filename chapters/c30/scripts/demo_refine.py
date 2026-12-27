"""Query rewriting and LLM reranking, driven by scripted fake models."""

import logging

from langchain_core.language_models import GenericFakeChatModel

from services.atlas_ai.db import connect
from services.atlas_ai.rag.answer import rewrite_query
from services.atlas_ai.rag.rerank import LLMReranker
from services.atlas_ai.rag.retrieve import retrieve
from tests.fakes import HashingEmbeddings

logging.basicConfig(level=logging.WARNING, format="%(levelname)s %(message)s")
history = [
    ("user", "What are the rate limits for the Pro tier?"),
    ("assistant", "Pro keys allow 600 requests per minute [1]."),
]
writer = GenericFakeChatModel(
    messages=iter(["How often must Pulse API keys be rotated?"])
)
print("rewritten:", rewrite_query("And how often do I rotate them?", history, writer))

query = "what to do when PulseNullRateHigh fires"
with connect("postgresql://postgres:postgres@localhost:5432/c30") as conn:
    candidates = retrieve(query, 1, k=6, conn=conn, embeddings=HashingEmbeddings())
print("retrieved:", [f"{c.document_id}.{c.chunk_index}" for c in candidates])

judge = GenericFakeChatModel(messages=iter(['{"ranking": [4, 1, 4]}', "Passage 4!"]))
reranker = LLMReranker(judge)
print(
    "reranked: ",
    [f"{c.document_id}.{c.chunk_index}" for c in reranker.rerank(query, candidates, 3)],
)
print(
    "fallback: ",
    [f"{c.document_id}.{c.chunk_index}" for c in reranker.rerank(query, candidates, 3)],
)
