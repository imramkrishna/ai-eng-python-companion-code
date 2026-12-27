from pathlib import Path

import pandas as pd

from pulse.narrative import check_numbers, load_guide, select_guidance
from pulse.narrative_facts import monthly_facts
from pulse.prompting import PromptRegistry

hourly = pd.read_csv("data/pulse_hourly_2025.csv", parse_dates=["time"])
facts = monthly_facts(hourly, "2025-11")
guidance = select_guidance(load_guide(Path("data/docs")), facts)
prompt = PromptRegistry().get("monthly_narrative").render(facts=facts, guidance=guidance)

narrative = Path("narrative_sample.txt").read_text(encoding="utf-8")
print(check_numbers(narrative, [prompt.user]))

tampered = narrative.replace("77.5", "212.4").replace("up 252.4%", "up 250%")
for problem in check_numbers(tampered, [prompt.user]).unsupported:
    print(f"{problem.value:>6}  ...{problem.context}...")
