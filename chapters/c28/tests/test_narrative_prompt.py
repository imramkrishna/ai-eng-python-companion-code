import os
from pathlib import Path

import pytest
from jinja2 import UndefinedError

from pulse.narrative import check_numbers, select_guidance
from pulse.narrative_facts import CityMonth, MonthlyFacts
from pulse.prompting import PromptRegistry

GOLDEN = Path(__file__).parent / "golden"
GUIDE = Path("data/docs/aqi-guide.md").read_text(encoding="utf-8")


@pytest.fixture
def facts() -> MonthlyFacts:
    """A small, hand-checked month: the fixture never changes with the data."""
    city = CityMonth(
        city="Dharan",
        pm25_mean=33.7,
        change_pct=157.6,
        worst_date="2025-11-29",
        worst_pm25=49.1,
        unhealthy_days=0,
        valid_days=29,
        insufficient_days=1,
    )
    return MonthlyFacts(
        period="2025-11",
        previous_period="2025-10",
        cities=[city],
        highest_city="Dharan",
        cleanest_city="Dharan",
    )


def test_rendered_prompt_matches_golden(facts: MonthlyFacts) -> None:
    prompt = (
        PromptRegistry()
        .get("monthly_narrative", "v2")
        .render(facts=facts, guidance=select_guidance(GUIDE, facts))
    )
    rendered = f"=== system ===\n{prompt.system}\n=== user ===\n{prompt.user}\n"
    golden = GOLDEN / "monthly_narrative_v2.txt"
    if os.environ.get("UPDATE_GOLDEN") or not golden.exists():
        golden.write_text(rendered, encoding="utf-8")
    assert rendered == golden.read_text(encoding="utf-8")


def test_missing_variable_fails_loudly(facts: MonthlyFacts) -> None:
    with pytest.raises(UndefinedError):
        PromptRegistry().get("monthly_narrative", "v2").render(facts=facts)


@pytest.mark.parametrize(
    ("text", "bad"),
    [
        ("Dharan averaged 33.7 µg/m³, worst on 29 November.", []),
        ("Dharan averaged 34 µg/m³.", ["34"]),
        ("Dharan's PM2.5 rose 157.6%, about 2.6 times October.", ["2.6"]),
    ],
)
def test_check_numbers(facts: MonthlyFacts, text: str, bad: list[str]) -> None:
    source = facts.model_dump_json()
    assert [u.value for u in check_numbers(text, [source]).unsupported] == bad
