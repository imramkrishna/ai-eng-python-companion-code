import pytest

from services.atlas_ai.evals.offline_retriever import BM25Retriever

from .golden_cases import DATA


@pytest.fixture(scope="session")
def retriever() -> BM25Retriever:
    return BM25Retriever.from_dir(DATA / "docs")
