import time
from concurrent.futures import ThreadPoolExecutor

CITIES = ["kathmandu", "pokhara", "biratnagar", "bharatpur", "dharan"]


def fetch_forecast(city: str) -> str:
    """Stand-in for a blocking HTTP call made with requests or a sync SDK."""
    time.sleep(0.5)  # waiting on the network; the GIL is released meanwhile
    return f"{city}: 200 OK"


def main() -> None:
    start = time.perf_counter()
    sequential = [fetch_forecast(city) for city in CITIES]
    print(f"sequential: {time.perf_counter() - start:.2f} s")

    start = time.perf_counter()
    with ThreadPoolExecutor(max_workers=5) as pool:
        threaded = list(pool.map(fetch_forecast, CITIES))
    print(f"threaded:   {time.perf_counter() - start:.2f} s")
    assert threaded == sequential  # map() preserves input order


if __name__ == "__main__":
    main()
