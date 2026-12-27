"""Simulate 1,000 questions through a two-tier cascade vs the big model alone."""

import random
from decimal import Decimal

from services.atlas_ai.routing import Reply, cascade, grounded

rng = random.Random(36)


def small(q: str) -> Reply:
    ok = rng.random() < 0.8  # the small model handles ~80% of Atlas questions
    text = "Restart the worker [runbook#3]." if ok else "I'm not sure."
    return Reply(text, "gpt-5.4-mini", 2400, 120)


def large(q: str) -> Reply:
    return Reply("Restart the worker, then backfill [runbook#3].", "gpt-5.4", 2400, 160)


routed = big_only = Decimal(0)
escalations = 0
for i in range(1000):
    reply, spent = cascade(f"q{i}", [small, large], accept=grounded)
    routed += spent
    escalations += reply.model == "gpt-5.4"
    big_only += large(f"q{i}").cost

print(f"escalated:     {escalations} of 1000")
print(f"big model only ${big_only:.2f}")
print(f"cascade        ${routed:.2f}  ({routed / big_only:.0%} of the cost)")
