"""Summarize many notes concurrently, within a limit, and track spend."""

import asyncio
from dataclasses import dataclass, field
from decimal import Decimal
from pathlib import Path

from openai import AsyncOpenAI

# USD per million tokens. HYPOTHETICAL numbers: copy real ones from your
# provider's pricing page into configuration, never into code.
PRICES = {"gpt-5.4-mini": (Decimal("0.25"), Decimal("2.00"))}


@dataclass
class UsageTracker:
    calls: int = 0
    input_tokens: int = 0
    output_tokens: int = 0
    by_model: dict[str, Decimal] = field(default_factory=dict)

    def record(self, model: str, input_tokens: int, output_tokens: int) -> None:
        price_in, price_out = PRICES.get(model, (Decimal(0), Decimal(0)))
        cost = (input_tokens * price_in + output_tokens * price_out) / 1_000_000
        self.calls += 1
        self.input_tokens += input_tokens
        self.output_tokens += output_tokens
        self.by_model[model] = self.by_model.get(model, Decimal(0)) + cost

    @property
    def cost_usd(self) -> Decimal:
        return sum(self.by_model.values(), Decimal(0))


async def summarize_all(
    client: AsyncOpenAI,
    notes: list[str],
    model: str,
    tracker: UsageTracker,
    max_in_flight: int = 8,
) -> list[str | BaseException]:
    semaphore = asyncio.Semaphore(max_in_flight)

    async def one(note: str) -> str:
        async with semaphore:  # at most max_in_flight requests on the wire
            response = await client.responses.create(
                model=model,
                instructions="Rewrite this field note as one clear sentence.",
                input=note,
                max_output_tokens=80,
            )
        # response.model may carry a dated suffix; price by the alias we sent
        tracker.record(model, response.usage.input_tokens, response.usage.output_tokens)
        return response.output_text

    return await asyncio.gather(*(one(n) for n in notes), return_exceptions=True)


async def main() -> None:
    notes = Path("data/raw/field_notes.txt").read_text().splitlines()
    tracker = UsageTracker()
    async with AsyncOpenAI() as client:
        results = await summarize_all(client, notes, "gpt-5.4-mini", tracker)
    for result in results:
        print("ERROR" if isinstance(result, BaseException) else "OK   ", result)
    print(
        f"{tracker.calls} calls, {tracker.input_tokens} in, "
        f"{tracker.output_tokens} out, ${tracker.cost_usd:.6f}"
    )


if __name__ == "__main__":
    asyncio.run(main())
