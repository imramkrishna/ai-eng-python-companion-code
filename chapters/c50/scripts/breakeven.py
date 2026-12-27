"""When does a self-hosted model become cheaper than paying per token?"""

import math
from dataclasses import dataclass

HOURS_PER_MONTH = 730


@dataclass(frozen=True)
class Workload:
    input_tokens: int = 2_000  # system prompt + six retrieved chunks + question
    output_tokens: int = 150


@dataclass(frozen=True)
class ApiOption:
    name: str
    usd_in_per_mtok: float
    usd_out_per_mtok: float

    def per_request(self, w: Workload) -> float:
        return (
            w.input_tokens * self.usd_in_per_mtok
            + w.output_tokens * self.usd_out_per_mtok
        ) / 1e6


@dataclass(frozen=True)
class LocalServer:
    name: str
    hardware_usd: float  # purchase price, amortized below
    months: int  # amortization period
    watts: float  # average draw while serving
    usd_per_kwh: float
    ops_hours: float  # monthly patching, monitoring, model updates
    usd_per_ops_hour: float
    seconds_per_request: float  # measured with your harness, not guessed
    utilization: float = 0.4  # traffic is bursty: you cannot run at 100%

    def fixed_monthly(self) -> float:
        power = self.watts / 1000 * HOURS_PER_MONTH * self.usd_per_kwh
        ops = self.ops_hours * self.usd_per_ops_hour
        return self.hardware_usd / self.months + power + ops

    def capacity(self) -> int:
        """Requests per month one server can absorb at the target utilization."""
        busy_seconds = HOURS_PER_MONTH * 3600 * self.utilization
        return int(busy_seconds / self.seconds_per_request)

    def monthly_cost(self, requests: int) -> float:
        servers = max(1, math.ceil(requests / self.capacity()))
        return servers * self.fixed_monthly()


work = Workload()
apis = [  # HYPOTHETICAL prices (USD per 1M tokens), matching the harness
    ApiOption("small API model", 0.25, 2.00),
    ApiOption("large API model", 3.00, 15.00),
]
local = LocalServer(
    "workstation, 24 GB GPU",
    hardware_usd=2_800,
    months=36,
    watts=300,
    usd_per_kwh=0.12,
    ops_hours=4,
    usd_per_ops_hour=25,
    seconds_per_request=2.2,  # ~0.7 s prefill + 150 tokens at ~100 tok/s
)

if __name__ == "__main__":
    fixed = local.fixed_monthly()
    print(f"Local fixed cost: ${fixed:,.2f}/month, capacity {local.capacity():,} req")
    for api in apis:
        unit = api.per_request(work)
        breakeven = fixed / unit
        print(
            f"{api.name}: ${unit:.5f}/request -> break-even at "
            f"{breakeven:,.0f} req/month ({breakeven / 30:,.0f}/day)"
        )
    for daily in (2_000, 20_000, 100_000):
        monthly = daily * 30
        costs = ", ".join(
            f"{a.name} ${a.per_request(work) * monthly:,.0f}" for a in apis
        )
        print(f"{daily:>7,}/day: local ${local.monthly_cost(monthly):,.0f}, {costs}")
