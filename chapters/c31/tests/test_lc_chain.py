import pytest
from langchain_core.documents import Document
from langchain_core.messages import AIMessage
from langchain_core.runnables import RunnableLambda

from services.atlas_ai.rag.lc_chain import ABSTAIN, build_rag_chain
from tests.fakes import scripted

DOCS = [
    Document(
        "Keys expire after 90 days.", metadata={"source": "api.md", "chunk_index": 4}
    ),
    Document(
        "Rotate secrets within 1 hour.", metadata={"source": "sec.md", "chunk_index": 4}
    ),
]


def cited(answer: str, ids: list[int]) -> AIMessage:
    args = {"answer": answer, "source_ids": ids}
    return AIMessage("", tool_calls=[{"name": "CitedAnswer", "args": args, "id": "1"}])


@pytest.fixture
def retriever() -> RunnableLambda:
    return RunnableLambda(lambda question: DOCS)


def test_citations_map_to_chunks(retriever: RunnableLambda) -> None:
    chain = build_rag_chain(retriever, scripted(cited("90 days [1].", [1])))
    result = chain.invoke("When do keys expire?")
    assert result.citations == [{"n": 1, "source": "api.md", "chunk_index": 4}]


def test_invalid_and_duplicate_ids_are_dropped(retriever: RunnableLambda) -> None:
    chain = build_rag_chain(retriever, scripted(cited("x", [2, 2, 7, 0])))
    assert [c["n"] for c in chain.invoke("q").citations] == [2]


def test_abstains_without_calling_model() -> None:
    empty = RunnableLambda(lambda question: [])
    chain = build_rag_chain(empty, scripted())  # no replies scripted: a call fails
    assert chain.invoke("Who won the 1998 World Cup?").text == ABSTAIN


def test_falls_back_when_primary_fails(retriever: RunnableLambda) -> None:
    broken = scripted()  # raises on first call: nothing scripted
    chain = build_rag_chain(
        retriever, broken, fallback=scripted(cited("From backup [2].", [2]))
    )
    assert chain.invoke("q").text == "From backup [2]."
