"""Atlas RAG answer chain, rebuilt with LCEL."""

from typing import Any

from langchain_core.documents import Document
from langchain_core.language_models import BaseChatModel
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.runnables import Runnable, RunnableLambda, RunnablePassthrough
from pydantic import BaseModel, Field

from services.atlas_ai.rag.answer import Answer

ABSTAIN = "I don't know. The Pulse Labs documents I can see do not cover that."

SYSTEM = """You are Atlas, the Pulse Labs internal assistant.
Answer ONLY from the numbered sources. Cite every claim with its source
number. If the sources do not contain the answer, say you don't know."""

PROMPT = ChatPromptTemplate.from_messages(
    [("system", SYSTEM), ("human", "Sources:\n{context}\n\nQuestion: {question}")]
)


class CitedAnswer(BaseModel):
    """An answer grounded in the numbered sources."""

    answer: str = Field(description="The answer, citing sources like [2]")
    source_ids: list[int] = Field(description="Numbers of the sources used")


def format_sources(docs: list[Document]) -> str:
    return "\n\n".join(
        f"[{n}] {d.metadata['source']} § {d.metadata.get('h2', '')}\n{d.page_content}"
        for n, d in enumerate(docs, start=1)
    )


def to_answer(state: dict[str, Any]) -> Answer:
    docs: list[Document] = state["docs"]
    result: CitedAnswer = state["result"]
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


def build_rag_chain(
    retriever: Runnable[str, list[Document]],
    model: BaseChatModel,
    fallback: BaseChatModel | None = None,
) -> Runnable[str, Answer]:
    """question -> retrieve -> prompt -> structured LLM call -> Answer."""
    llm = model.with_structured_output(CitedAnswer)
    if fallback is not None:
        llm = llm.with_fallbacks([fallback.with_structured_output(CitedAnswer)])
    generate = (
        RunnablePassthrough.assign(context=lambda s: format_sources(s["docs"]))
        | RunnablePassthrough.assign(result=PROMPT | llm)
        | to_answer
    )
    abstain = RunnableLambda(lambda _: Answer(text=ABSTAIN, citations=[]))

    def route(state: dict[str, Any]) -> Runnable:
        return generate if state["docs"] else abstain

    chain = {"question": RunnablePassthrough(), "docs": retriever} | RunnableLambda(
        route
    )
    return chain.with_config(run_name="atlas_rag")
