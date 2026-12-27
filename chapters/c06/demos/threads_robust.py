import random
import time
from concurrent.futures import ThreadPoolExecutor, as_completed

CITIES = ["kathmandu", "pokhara", "biratnagar", "bharatpur", "dharan"]


def fetch_forecast(city: str) -> dict[str, float]:
    time.sleep(random.uniform(0.2, 0.8))  # variable network latency
    if city == "dharan":
        raise ConnectionError(f"{city}: upstream returned 503")
    return {"temperature_2m": round(random.uniform(10, 25), 1)}


def main() -> None:
    random.seed(6)
    results: dict[str, dict[str, float]] = {}
    with ThreadPoolExecutor(max_workers=4) as pool:
        futures = {pool.submit(fetch_forecast, city): city for city in CITIES}
        for future in as_completed(futures, timeout=5):
            city = futures[future]
            try:
                results[city] = future.result()  # re-raises the worker's error
            except ConnectionError as exc:
                print(f"failed: {exc}")
            else:
                print(f"done:   {city:<10} {results[city]}")
    print(f"{len(results)}/{len(CITIES)} cities fetched")


if __name__ == "__main__":
    main()
