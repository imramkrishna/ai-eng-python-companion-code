from langgraph.checkpoint.memory import InMemorySaver
from langgraph.func import entrypoint, task

MARCH_PM25 = {"kathmandu": 58.2, "pokhara": 31.4, "dharan": 41.7}  # µg/m³


@task
def city_mean(city: str) -> float:
    return MARCH_PM25[city]  # imagine a warehouse query here


@entrypoint(checkpointer=InMemorySaver())
def worst_city(cities: list[str]) -> str:
    futures = {c: city_mean(c) for c in cities}  # tasks start in parallel
    means = {c: f.result() for c, f in futures.items()}
    worst = max(means, key=means.get)
    return f"{worst} ({means[worst]} µg/m³)"


config = {"configurable": {"thread_id": "march-brief"}}
print(worst_city.invoke(["kathmandu", "pokhara", "dharan"], config))
