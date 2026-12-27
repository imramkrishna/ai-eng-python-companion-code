from pathlib import Path

import pandas as pd

from pulse.context import count_tokens
from pulse.narrative import load_guide, select_guidance
from pulse.narrative_facts import monthly_facts
from pulse.prompting import PromptRegistry

hourly = pd.read_csv("data/pulse_hourly_2025.csv", parse_dates=["time"])
facts = monthly_facts(hourly, "2025-11")
registry = PromptRegistry()
print(registry.versions("monthly_narrative"))
template = registry.get("monthly_narrative")  # latest
prompt = template.render(
    facts=facts, guidance=select_guidance(load_guide(Path("data/docs")), facts)
)
print(prompt.prompt_id, prompt.sha256)
print("tokens:", count_tokens(prompt.system), "+", count_tokens(prompt.user))
print("=== user ===")
print(prompt.user)
