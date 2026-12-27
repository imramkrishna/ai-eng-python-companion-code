"""The Pulse daily run as a Prefect 3 flow."""

from datetime import date

from prefect import flow, task

attempts: dict[str, int] = {}


@task(retries=3, retry_delay_seconds=[1, 2, 4])
def fetch_city(city: str, run_date: date) -> int:
    attempts[city] = attempts.get(city, 0) + 1
    if city == "pokhara" and attempts[city] == 1:
        raise ConnectionError("upstream timed out")  # Prefect retries the task
    return 24  # a real task would call the Chapter 4 DataSource


@flow(name="pulse-daily", log_prints=True)
def pulse_daily(run_date: date) -> int:
    cities = ["kathmandu", "pokhara", "biratnagar", "bharatpur", "dharan"]
    total = sum(fetch_city(city, run_date) for city in cities)
    print(f"loaded {total} rows for {run_date}")
    return total


if __name__ == "__main__":
    pulse_daily(date(2025, 3, 14))  # or: pulse_daily.serve(cron="15 6 * * *")
