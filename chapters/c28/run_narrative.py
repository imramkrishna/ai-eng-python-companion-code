import logging
from pathlib import Path

import pandas as pd

from pulse.narrative import load_guide, write_narrative
from pulse.narrative_facts import monthly_facts

logging.basicConfig(level=logging.WARNING, format="%(levelname)s %(message)s")

DRAFTS = [
    # Draft 1: fluent, plausible, and wrong in two places.
    "... Biratnagar had the highest mean PM2.5 at 48.2 µg/m³, about 4 times its "
    "October level, with 10 days rated Unhealthy or worse. Kathmandu averaged "
    "39.5 µg/m³ and had 3 Unhealthy days, peaking on 28 November.",
    # Draft 2: after feedback, only numbers from <facts>.
    "... Biratnagar had the highest mean PM2.5 at 48.2 µg/m³, up 252.4% on "
    "October, with 10 days rated Unhealthy or worse. Kathmandu averaged 39.5 "
    "µg/m³ with 2 such days, peaking at 55.6 µg/m³ on 28 November.",
]
seen: list[str] = []


def scripted(system: str, user: str) -> str:
    seen.append(user)
    return DRAFTS[len(seen) - 1]


hourly = pd.read_csv("data/pulse_hourly_2025.csv", parse_dates=["time"])
facts = monthly_facts(hourly, "2025-11")
result = write_narrative(facts, load_guide(Path("data/docs")), scripted)
print(result.prompt_id, result.prompt_sha256, "attempts:", result.attempts)
print(seen[1][seen[1].index("<feedback>") :])
