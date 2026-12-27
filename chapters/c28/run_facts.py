import pandas as pd

from pulse.narrative_facts import monthly_facts, round_half_up

print(round(35.25, 1), round_half_up(35.25), round(0.125, 2), round_half_up(0.125, 2))

hourly = pd.read_csv("data/pulse_hourly_2025.csv", parse_dates=["time"])
facts = monthly_facts(hourly, "2025-11")
table = pd.DataFrame([c.model_dump() for c in facts.cities]).set_index("city")
print(table.T)
print(f"highest: {facts.highest_city}, cleanest: {facts.cleanest_city}")
