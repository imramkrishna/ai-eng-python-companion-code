import numpy as np
import pytest

from pulse.stats import bootstrap_ci, compare_groups


def test_bootstrap_ci_brackets_the_estimate():
    rng = np.random.default_rng(1)
    ci = bootstrap_ci(rng.lognormal(3, 0.5, 200), n_resamples=2_000)
    assert ci.low < ci.estimate < ci.high


def test_compare_groups_detects_a_real_shift():
    rng = np.random.default_rng(2)
    result = compare_groups(rng.normal(60, 10, 80), rng.normal(50, 10, 80))
    assert result.welch_p < 0.001
    assert result.diff_ci.low > 0
    assert 0.7 < result.hedges_g < 1.4


def test_compare_groups_false_positive_rate_is_near_alpha():
    rng = np.random.default_rng(3)
    pvals = [
        compare_groups(rng.normal(0, 1, 30), rng.normal(0, 1, 30)).welch_p
        for _ in range(2_000)
    ]
    assert 0.035 < np.mean(np.array(pvals) < 0.05) < 0.065


def test_too_few_values_is_an_error():
    with pytest.raises(ValueError, match="at least 3"):
        compare_groups([1.0, 2.0], [1.0, 2.0, 3.0])
