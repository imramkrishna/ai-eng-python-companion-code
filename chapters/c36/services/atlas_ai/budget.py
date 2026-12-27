"""Per-user daily spend limits, enforced atomically in Redis."""

from datetime import UTC, datetime
from decimal import Decimal

import redis

MICRO = 1_000_000  # store micro-dollars: Redis integers, no float drift


class BudgetExceeded(Exception):
    pass


class BudgetGuard:
    def __init__(self, r: redis.Redis, daily_limit_usd: Decimal) -> None:
        self.r = r
        self.limit = int(daily_limit_usd * MICRO)

    def _key(self, user_id: int) -> str:
        return f"atlas:spend:{user_id}:{datetime.now(UTC):%Y-%m-%d}"

    def reserve(self, user_id: int, estimate_usd: Decimal) -> int:
        """Claim an estimated cost before the call; refuse if over the limit."""
        amount = int(estimate_usd * MICRO)
        key = self._key(user_id)
        pipe = self.r.pipeline()  # MULTI/EXEC: both commands or neither
        pipe.incrby(key, amount)
        pipe.expire(key, 2 * 86_400)
        spent, _ = pipe.execute()
        if spent > self.limit:
            self.r.decrby(key, amount)  # give the reservation back
            already = (spent - amount) / MICRO
            raise BudgetExceeded(f"user {user_id} has spent ${already:.4f} today")
        return amount

    def settle(self, user_id: int, reserved: int, actual_usd: Decimal) -> None:
        """Replace the estimate with the real cost once usage is known."""
        self.r.incrby(self._key(user_id), int(actual_usd * MICRO) - reserved)

    def spent_usd(self, user_id: int) -> Decimal:
        return Decimal(int(self.r.get(self._key(user_id)) or 0)) / MICRO
