from services.atlas_ai.rag.rerank import RERANK_TOP_N


def test_top_n_positive():
    assert RERANK_TOP_N > 0
    assert RERANK_TOP_N <= 10
