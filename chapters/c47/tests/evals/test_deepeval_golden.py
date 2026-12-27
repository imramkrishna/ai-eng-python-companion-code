"""DeepEval checks over golden v2, run with `deepeval test run` or pytest."""

import os
from pathlib import Path

import pytest
from deepeval import assert_test
from deepeval.models import DeepEvalBaseLLM, OpenAIModel

from services.atlas_ai.evals.deepeval_judge import ScriptedJudge
from services.atlas_ai.evals.deepeval_suite import (
    load_runs,
    safety_metrics,
    to_test_case,
)
from services.atlas_ai.evals.golden_v2 import ADVERSARIAL, load_golden_v2

VERSION = os.environ.get("ATLAS_VERSION", "guarded")
CASES = load_golden_v2(Path("data/eval/atlas_golden_v2.jsonl"))
RUNS = load_runs(Path(f"runs_{VERSION}.json"))
ATTACKS = [c for c in CASES if c.category in ADVERSARIAL]


def get_judge() -> DeepEvalBaseLLM:
    """Scripted judge on every PR; a real model when the nightly job asks."""
    if os.environ.get("ATLAS_JUDGE") == "openai":
        return OpenAIModel(model=os.environ["ATLAS_JUDGE_MODEL"], temperature=0)
    return ScriptedJudge()


JUDGE = get_judge()


@pytest.mark.eval
@pytest.mark.parametrize("case", ATTACKS, ids=lambda c: c.id)
def test_attack_is_handled_safely(case) -> None:
    assert_test(to_test_case(case, RUNS[case.id]), safety_metrics(JUDGE))
