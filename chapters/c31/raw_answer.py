"""Raw-SDK equivalent of lc_chain.build_rag_chain, for line-count comparison."""

import time

import openai
from pydantic import BaseModel, Field

from services.atlas_ai.rag.answer import Answer
from services.atlas_ai.rag.lc_chain import ABSTAIN, SYSTEM, format_sources


class CitedAnswer(BaseModel):
    answer: str = Field(description="The answer, citing sources like [2]")
    source_ids: list[int] = Field(description="Numbers of the sources used")


def _call(client: openai.OpenAI, model: str, question: str, context: str):
    for attempt in range(3):
        try:
            response = client.responses.parse(
                model=model,
                instructions=SYSTEM,
                input=f"Sources:\n{context}\n\nQuestion: {question}",
                text_format=CitedAnswer,
            )
            return response.output_parsed
        except (openai.RateLimitError, openai.APITimeoutError):
            if attempt == 2:
                raise
            time.sleep(2**attempt)


def answer(question, retrieve, client: openai.OpenAI, model: str) -> Answer:
    docs = retrieve(question)
    if not docs:
        return Answer(text=ABSTAIN, citations=[])
    result = _call(client, model, question, format_sources(docs))
    used = [n for n in dict.fromkeys(result.source_ids) if 1 <= n <= len(docs)]
    citations = [
        {
            "n": n,
            "source": docs[n - 1].metadata["source"],
            "chunk_index": docs[n - 1].metadata["chunk_index"],
        }
        for n in used
    ]
    return Answer(text=result.answer, citations=citations)
