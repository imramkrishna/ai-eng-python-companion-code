"""Budgets and caching in front of a (fake) model, against real Redis."""

import time
from decimal import Decimal

import redis

from services.atlas_ai.answer_cache import AnswerCache, cache_key
from services.atlas_ai.budget import BudgetExceeded, BudgetGuard
from services.atlas_ai.pricing import cost_usd

r = redis.Redis(host="localhost", port=6379, db=4, decode_responses=True)
r.flushdb()  # demo only: db 4 belongs to this chapter
guard = BudgetGuard(r, daily_limit_usd=Decimal("0.02"))
cache = AnswerCache(r, ttl_s=600)


def ask(user_id: int, question: str, prompt_version: str = "rag-v3") -> str:
    key = cache_key(
        model="gpt-5.4",
        prompt=prompt_version,
        owner=user_id,
        q=question.strip().lower(),
    )
    if (hit := cache.get(key)) is not None:
        return f"cache  {hit['answer']}"
    reserved = guard.reserve(user_id, estimate_usd=Decimal("0.009"))
    time.sleep(0.5)  # the model call would happen here
    actual = cost_usd("gpt-5.4", 2950, 420)
    guard.settle(user_id, reserved, actual)
    cache.put(key, {"answer": "Restart the ingest worker, then backfill."})
    return f"model  spent today ${guard.spent_usd(user_id)}"


questions = ["How do I recover from a sensor outage?"] * 2 + [
    "Who approves API keys?",
    "What is the PM2.5 breakpoint for Unhealthy?",
    "How long are logs retained?",
]
for q in questions:
    t0 = time.perf_counter()
    try:
        result = ask(7, q)
    except BudgetExceeded as exc:
        result = f"refused {exc}"
    print(f"{(time.perf_counter() - t0) * 1000:6.1f} ms  {result}")
print("other user:", ask(8, "Who approves API keys?"))
