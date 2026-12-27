import pytest

from services.atlas_ai.evals.golden import GoldenExample
from services.atlas_ai.evals.metrics import hit_at_k, recall_at_k
from services.atlas_ai.evals.offline_retriever import BM25Retriever
from services.atlas_ai.evals.run_retrieval import evaluate_retrieval

from .golden_cases import ANSWERABLE, GOLDEN, MULTI_DOC

THRESHOLDS = {"hit_at_3": 0.95, "recall_at_3": 0.90, "mrr": 0.90}


@pytest.mark.eval
@pytest.mark.parametrize("ex", ANSWERABLE, ids=lambda ex: ex.id)
def test_expected_doc_in_top3(retriever: BM25Retriever, ex: GoldenExample) -> None:
    ranked = [c.doc for c, _ in retriever.search(ex.question, k=3)]
    assert hit_at_k(ranked, ex.relevant_docs, 3) == 1.0, ranked


@pytest.mark.eval
@pytest.mark.parametrize("ex", MULTI_DOC, ids=lambda ex: ex.id)
def test_multi_doc_recall(retriever: BM25Retriever, ex: GoldenExample) -> None:
    ranked = [c.doc for c, _ in retriever.search_diverse(ex.question, k=3)]
    assert recall_at_k(ranked, ex.relevant_docs, 3) == 1.0, ranked


@pytest.mark.eval
def test_aggregate_thresholds(retriever: BM25Retriever) -> None:
    scores = evaluate_retrieval(
        GOLDEN, lambda q: [c.doc for c, _ in retriever.search(q, k=3)]
    )
    means = scores[list(THRESHOLDS)].mean()
    failing = {m: round(means[m], 3) for m, t in THRESHOLDS.items() if means[m] < t}
    assert not failing, f"below threshold: {failing}"
