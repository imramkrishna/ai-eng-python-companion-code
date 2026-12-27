from collections.abc import Iterator
from pathlib import Path

import pytest

from services.atlas_ai.bench.harness import run_call
from services.atlas_ai.bench.providers import Delta, StreamEvent, Usage
from services.atlas_ai.bench.routing import DataClass, choose_route
from services.atlas_ai.evals.golden import load_golden

CASES = {c.id: c for c in load_golden(Path("data/eval/atlas_golden.jsonl"))}


class ScriptedProvider:
    """Replays fixed deltas; optionally fails halfway through the stream."""

    name = "scripted"

    def __init__(self, pieces: list[str], fail: bool = False):
        self.pieces, self.fail = pieces, fail

    def stream(self, model, system, prompt, max_tokens) -> Iterator[StreamEvent]:
        for piece in self.pieces:
            yield Delta(piece)
        if self.fail:
            raise TimeoutError("read timed out")
        yield Usage(input_tokens=1_000, output_tokens=40)


def test_full_answer_scores_one_and_is_priced():
    answer = CASES["q03"].reference_answer
    result = run_call(ScriptedProvider(["", answer]), "fake-mini", CASES["q03"], "p")
    assert result.quality == 1.0
    assert result.cost_usd == pytest.approx((1_000 * 0.25 + 40 * 2.00) / 1e6)
    assert result.ttft_s is not None and result.ttft_s <= result.total_s


def test_abstention_is_right_only_when_unanswerable():
    idk = ScriptedProvider(["I don't know."])
    assert run_call(idk, "m", CASES["q28"], "p").quality == 1.0
    assert run_call(idk, "m", CASES["q03"], "p").quality == 0.0


def test_failure_is_recorded_not_raised():
    result = run_call(ScriptedProvider(["NPR"], fail=True), "m", CASES["q03"], "p")
    assert result.error.startswith("TimeoutError") and result.quality == 0.0


@pytest.mark.parametrize(
    ("text", "declared", "model"),
    [
        ("What are core hours?", DataClass.INTERNAL, "openai:gpt-5.4-mini"),
        ("Email asha@example.com the report", DataClass.INTERNAL, "ollama:qwen3:8b"),
        ("Call 9841234567 about the invoice", DataClass.PUBLIC, "ollama:qwen3:8b"),
        ("Summarize the salary bands", DataClass.INTERNAL, "ollama:qwen3:8b"),
    ],
)
def test_sensitive_text_stays_local(text, declared, model):
    route, _level = choose_route(text, declared)
    assert route.model == model
