"""Worked example: what do LLM features cost for Pulse Labs?"""

import pandas as pd

from services.atlas_ai.budget import ModelSpec, estimate_call, estimate_tokens

# HYPOTHETICAL prices and speeds, for arithmetic only. Look up current ones.
SMALL = ModelSpec(
    "small", 0.40, 1.60, ttft_s=0.4, tokens_per_s=150, context_window=400_000
)
LARGE = ModelSpec(
    "large", 3.00, 15.00, ttft_s=0.9, tokens_per_s=60, context_window=400_000
)

# 1. A weekly narrative report built from one week of daily stats.
df = pd.read_csv("data/pulse_hourly_2025.csv", parse_dates=["time"])
week = df[(df["time"] >= "2025-01-01") & (df["time"] < "2025-01-08")]
daily = (
    week.groupby(["city", week["time"].dt.date])
    .agg(
        pm25_mean=("pm2_5", "mean"),
        pm25_max=("pm2_5", "max"),
        temp_mean=("temperature_2m", "mean"),
        rain_mm=("precipitation", "sum"),
    )
    .round(1)
)
system = (
    "You are the Pulse Labs analyst. Write a 300-word weekly air-quality summary "
    "for each city, cite the worst day, and use EPA PM2.5 category names."
)
prompt = system + "\n\n" + daily.to_csv()
n_in = estimate_tokens(prompt)
print(f"rows: {len(daily)}, prompt: {len(prompt):,} chars, ~{n_in:,} tokens")

for model, thinking in [(SMALL, 0), (LARGE, 0), (LARGE, 4_000)]:
    est = estimate_call(model, n_in, output_tokens=2_000, thinking_tokens=thinking)
    print(
        f"report  {model.name:<5} think={thinking:>5,}: ${est.cost_usd:.4f}, "
        f"{est.latency_s:5.1f} s"
    )

# 2. Atlas chat at scale: 2,000 questions a day, RAG context in every prompt.
for model in (SMALL, LARGE):
    est = estimate_call(model, input_tokens=4_500, output_tokens=350)
    monthly = est.cost_usd * 2_000 * 30
    print(
        f"atlas   {model.name:<5}: ${est.cost_usd:.5f}/question, "
        f"${monthly:,.0f}/month, {est.latency_s:.1f} s"
    )
