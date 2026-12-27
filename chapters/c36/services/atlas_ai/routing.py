"""Small model first; escalate only when the cheap answer is not good enough."""

from collections.abc import Callable
from dataclasses import dataclass
from decimal import Decimal

from .pricing import cost_usd


@dataclass
class Reply:
    text: str
    model: str
    input_tokens: int
    output_tokens: int

    @property
    def cost(self) -> Decimal:
        return cost_usd(self.model, self.input_tokens, self.output_tokens)


Tier = Callable[[str], Reply]


def cascade(
    question: str, tiers: list[Tier], accept: Callable[[Reply], bool]
) -> tuple[Reply, Decimal]:
    """Try tiers cheapest-first; return the first accepted reply and total cost."""
    spent = Decimal(0)
    for tier in tiers:
        reply = tier(question)
        spent += reply.cost  # a rejected attempt still costs money
        if accept(reply):
            break
    return reply, spent  # the last tier's reply is final even if not accepted


def grounded(reply: Reply) -> bool:
    """Cheap acceptance check: a cited, non-refusing answer."""
    return "[" in reply.text and "not sure" not in reply.text.lower()
