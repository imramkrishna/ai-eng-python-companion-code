import csv
import random
import statistics
import time
from collections.abc import Callable
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from pathlib import Path

DATA = Path(__file__).parent.parent / "data" / "pulse_hourly_2025.csv"
Job = tuple[str, str, list[float]]  # (city, pollutant, hourly values)
CI = tuple[str, str, float, float]  # (city, pollutant, low, high)


def load_jobs(path: Path) -> list[Job]:
    series: dict[tuple[str, str], list[float]] = {}
    with path.open(newline="") as f:
        for row in csv.DictReader(f):
            for pollutant in ("pm2_5", "pm10"):
                if row[pollutant]:  # skip sensor gaps (empty cells)
                    key = (row["city"], pollutant)
                    series.setdefault(key, []).append(float(row[pollutant]))
    return [(city, pol, values) for (city, pol), values in series.items()]


def bootstrap_ci(job: Job, n_resamples: int = 400) -> CI:
    """95% bootstrap confidence interval of the annual mean: pure-Python CPU work."""
    city, pollutant, values = job
    rng = random.Random(42)
    means = sorted(
        statistics.fmean(rng.choices(values, k=len(values))) for _ in range(n_resamples)
    )
    low, high = means[int(0.025 * n_resamples)], means[int(0.975 * n_resamples)]
    return city, pollutant, low, high


def best_of(label: str, run: Callable[[], list[CI]], repeats: int = 5) -> list[CI]:
    """Run several times and keep the fastest: the least noisy estimate."""
    times = []
    for _ in range(repeats):
        start = time.perf_counter()
        result = run()
        times.append(time.perf_counter() - start)
    print(f"{label:<22} best {min(times):5.2f} s   worst {max(times):5.2f} s")
    return result


def main() -> None:
    jobs = load_jobs(DATA)
    print(f"{len(jobs)} jobs, {sum(len(j[2]) for j in jobs):,} values")
    seq = best_of("sequential", lambda: [bootstrap_ci(j) for j in jobs])
    with ThreadPoolExecutor(max_workers=2) as pool:
        thr = best_of("threads (2 workers)", lambda: list(pool.map(bootstrap_ci, jobs)))
    with ProcessPoolExecutor(max_workers=2) as pool:
        prc = best_of(
            "processes (2 workers)", lambda: list(pool.map(bootstrap_ci, jobs))
        )
    assert seq == thr == prc  # same seeds, same answers
    city, pollutant, low, high = prc[0]
    print(f"{city} {pollutant}: 95% CI of mean [{low:.2f}, {high:.2f}]")


if __name__ == "__main__":
    main()
