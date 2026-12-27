import json
import os
from pathlib import Path

import pytest

from atlas_ai.rag.answer import (
    ABSTAIN,
    RetrievedChunk,
    answer_from_chunks,
    build_messages,
)

LEAVE = RetrievedChunk("employee-handbook.md", "Employees get 18 working days.")
AQI = RetrievedChunk("aqi-guide.md", "Good means PM2.5 up to 9.0.")


def test_keeps_valid_citations_and_drops_invented_ones(fake_model) -> None:
    model = fake_model("18 days [1]; AQI is separate [2]. See also [7].")
    result = answer_from_chunks("Leave?", [LEAVE, AQI], model)
    assert result.citations == ["employee-handbook.md", "aqi-guide.md"]


def test_no_chunks_means_no_model_call(fake_model) -> None:
    model = fake_model()  # an empty script: any call would raise StopIteration
    assert answer_from_chunks("Salary of the CEO?", [], model).text == ABSTAIN


def test_replays_recorded_provider_response(recorded_model) -> None:
    model = recorded_model("annual_leave")
    result = answer_from_chunks("How many days of annual leave?", [LEAVE], model)
    assert result.text.startswith("You get 18 working days")
    assert result.citations == ["employee-handbook.md"]


DATA = Path(__file__).parents[3] / "data"
needs_key = pytest.mark.skipif(
    "OPENAI_API_KEY" not in os.environ, reason="needs OPENAI_API_KEY"
)


@pytest.mark.live
@needs_key
def test_provider_contract() -> None:
    """Our code assumes .text is a string and usage is reported. Check for real."""
    from atlas_ai.llm import get_chat_model

    reply = get_chat_model().invoke(build_messages("Leave?", [LEAVE]))
    assert isinstance(reply.text, str) and reply.text
    assert reply.usage_metadata["input_tokens"] > 0


@pytest.mark.eval
@needs_key
def test_generation_quality_on_golden_set() -> None:
    """Oracle retrieval (the expected document) isolates the generation step."""
    from atlas_ai.llm import get_chat_model

    model, hits, total = get_chat_model(), 0, 0
    for line in (DATA / "eval" / "atlas_golden.jsonl").read_text().splitlines():
        item = json.loads(line)
        if item["type"] != "factual":
            continue
        doc = (DATA / "docs" / item["expected_doc"]).read_text(encoding="utf-8")
        result = answer_from_chunks(
            item["question"], [RetrievedChunk(item["expected_doc"], doc)], model
        )
        hits += sum(fact in result.text for fact in item["must_include"])
        total += len(item["must_include"])
    assert hits / total >= 0.8, f"fact recall {hits}/{total}"
