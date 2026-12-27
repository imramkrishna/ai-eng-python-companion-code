import pytest

from services.atlas_ai.evals.metrics import (
    hit_at_k,
    ndcg_at_k,
    recall_at_k,
    reciprocal_rank,
)
from services.atlas_ai.evals.trajectory import trajectory_match


def test_metrics_on_a_known_ranking() -> None:
    ranked, relevant = ["x", "a", "x", "b"], {"a", "b"}
    assert hit_at_k(ranked, relevant, 1) == 0.0
    assert recall_at_k(ranked, relevant, 2) == 0.5
    assert reciprocal_rank(ranked, relevant) == 0.5
    assert ndcg_at_k(ranked, relevant, 4) == pytest.approx(0.6509, abs=1e-4)


@pytest.mark.parametrize(
    ("actual", "mode", "expected"),
    [
        (["search_docs", "run_sql"], "strict", False),
        (["search_docs", "run_sql"], "unordered", True),
        (["run_sql"], "subset", True),
        (["run_sql", "search_docs", "search_docs"], "superset", True),
    ],
)
def test_trajectory_modes(actual: list[str], mode: str, expected: bool) -> None:
    reference = ["run_sql", "search_docs"]
    assert trajectory_match(actual, reference, mode) is expected
