"""Per-user request rate limits and daily token budgets in Redis."""

import time
from dataclasses import dataclass

import redis


class BudgetExceeded(Exception):
    def __init__(self, reason: str, retry_after: int) -> None:
        super().__init__(reason)
        self.retry_after = retry_after  # seconds, for a Retry-After header


@dataclass
class Budget:
    client: redis.Redis
    requests_per_minute: int = 10
    tokens_per_day: int = 200_000

    def check_request(self, user_id: int) -> None:
        """Count one request in the current minute; raise if over the limit."""
        window = int(time.time() // 60)
        key = f"atlas:rpm:{user_id}:{window}"
        pipe = self.client.pipeline()
        pipe.incr(key)
        pipe.expire(key, 120)  # keep a little longer than the window
        count, _ = pipe.execute()
        if count > self.requests_per_minute:
            raise BudgetExceeded("rate limit", retry_after=60 - int(time.time()) % 60)
        if int(self.client.get(self._token_key(user_id)) or 0) >= self.tokens_per_day:
            raise BudgetExceeded("daily token budget", retry_after=3600)

    def record_tokens(self, user_id: int, tokens: int) -> int:
        """Add the tokens a call actually used; returns today's total."""
        pipe = self.client.pipeline()
        pipe.incrby(self._token_key(user_id), tokens)
        pipe.expire(self._token_key(user_id), 2 * 86_400)
        total, _ = pipe.execute()
        return total

    @staticmethod
    def _token_key(user_id: int) -> str:
        return f"atlas:tokens:{user_id}:{time.strftime('%Y-%m-%d')}"
