"""LangChain's PGVectorStore, mapped onto the existing Atlas chunks table."""

from functools import lru_cache

from langchain_core.documents import Document
from langchain_core.runnables import Runnable
from langchain_postgres import PGEngine, PGVectorStore

from services.atlas_ai.llm import (
    get_chat_model,
    get_embeddings,
    get_fallback_chat_model,
)
from services.atlas_ai.rag.answer import Answer
from services.atlas_ai.rag.lc_chain import build_rag_chain

ATLAS_URL = "postgresql+psycopg://postgres:postgres@localhost:5432/atlas"


@lru_cache
def get_store(url: str = ATLAS_URL) -> PGVectorStore:
    return PGVectorStore.create_sync(
        engine=PGEngine.from_connection_string(url=url),
        embedding_service=get_embeddings(),
        table_name="chunks",
        id_column="id",
        content_column="content",
        embedding_column="embedding",
        metadata_columns=["document_id", "owner_id", "chunk_index"],
        metadata_json_column="metadata",
    )


def owner_retriever(
    store: PGVectorStore, owner_id: int, k: int = 6
) -> Runnable[str, list[Document]]:
    """Vector search restricted to one tenant's chunks."""
    return store.as_retriever(
        search_kwargs={"k": k, "filter": {"owner_id": {"$eq": owner_id}}}
    )


def answer_lc(question: str, owner_id: int) -> Answer:
    chain = build_rag_chain(
        owner_retriever(get_store(), owner_id),
        get_chat_model(),
        get_fallback_chat_model(),
    )
    return chain.invoke(question, config={"metadata": {"owner_id": owner_id}})
