"""Model prices and cost arithmetic. Prices belong in configuration."""

from decimal import Decimal

# USD per million tokens (input, output). HYPOTHETICAL values for the book:
# load real ones from settings, and update them when your provider changes them.
PRICES: dict[str, tuple[Decimal, Decimal]] = {
    "gpt-5.4-mini": (Decimal("0.25"), Decimal("2.00")),
    "gpt-5.4": (Decimal("1.25"), Decimal("10.00")),
}


def cost_usd(model: str, input_tokens: int, output_tokens: int) -> Decimal:
    price_in, price_out = PRICES.get(model, (Decimal(0), Decimal(0)))
    return (input_tokens * price_in + output_tokens * price_out) / 1_000_000
