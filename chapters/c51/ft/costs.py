"""Back-of-envelope costs: one LoRA training run and serving vs a hosted API.

Every price below is a placeholder. Replace it with a current quote before
you show the numbers to anyone who signs a budget.
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class TrainingRun:
    examples: int
    tokens_per_example: int
    epochs: int
    tokens_per_second: float  # measure this on a 50-step trial run
    gpu_price_per_hour: float
    runs: int = 6  # nobody trains once: sweeps, bug fixes, data revisions

    def gpu_hours(self) -> float:
        tokens = self.examples * self.tokens_per_example * self.epochs
        return tokens / self.tokens_per_second / 3600 * self.runs

    def cost(self) -> float:
        return self.gpu_hours() * self.gpu_price_per_hour


@dataclass(frozen=True)
class Serving:
    requests_per_day: int
    tokens_per_request: int
    api_price_per_million: float  # blended input + output price of a hosted model
    gpu_price_per_hour: float  # one always-on GPU running the merged fine-tune

    def api_per_month(self) -> float:
        tokens = self.requests_per_day * 30 * self.tokens_per_request
        return tokens / 1e6 * self.api_price_per_million

    def self_hosted_per_month(self) -> float:
        return self.gpu_price_per_hour * 24 * 30

    def break_even_requests_per_day(self) -> float:
        per_request = self.tokens_per_request / 1e6 * self.api_price_per_million
        return self.self_hosted_per_month() / 30 / per_request


run = TrainingRun(
    examples=5_000,
    tokens_per_example=400,
    epochs=3,
    tokens_per_second=2_500,
    gpu_price_per_hour=2.0,
)
print(
    f"training: {run.gpu_hours():.1f} GPU-hours, ${run.cost():,.0f} for {run.runs} runs"
)

for rpd in (2_000, 50_000, 500_000):
    s = Serving(
        rpd, tokens_per_request=600, api_price_per_million=1.0, gpu_price_per_hour=1.2
    )
    print(
        f"{rpd:>7,} req/day  API ${s.api_per_month():>8,.0f}/mo  "
        f"self-hosted ${s.self_hosted_per_month():>6,.0f}/mo"
    )
print(f"break-even: {s.break_even_requests_per_day():,.0f} requests/day")
