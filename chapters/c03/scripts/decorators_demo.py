"""Exercise @retry, @timed and @cache on stand-ins for slow, flaky I/O."""

import logging
import time
from functools import cache

from pulse.decorators import retry, timed

logging.basicConfig(level=logging.INFO, format="%(levelname)-7s %(message)s")
calls = 0


@retry(times=4, backoff=0.1, exceptions=(ConnectionError,))
def fetch_air_quality(city: str) -> dict[str, float]:
    """Pretend API call that fails twice before succeeding."""
    global calls
    calls += 1
    if calls < 3:
        raise ConnectionError(f"timeout #{calls}")
    return {"pm2_5": 83.8}


@timed
@cache
def station_elevation(city: str) -> int:
    """Pretend slow lookup (a file or API) whose answer never changes."""
    time.sleep(0.3)
    return {"Kathmandu": 1400, "Pokhara": 822, "Dharan": 349}[city]


print(fetch_air_quality("Kathmandu"))
print([station_elevation(city) for city in ("Kathmandu", "Pokhara", "Kathmandu")])
print(station_elevation.__wrapped__.cache_info())  # reach the @cache layer
