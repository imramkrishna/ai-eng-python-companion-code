from collections.abc import Callable


def make_running_mean() -> Callable[[float], float]:
    """Return a function that folds in one value and returns the mean so far."""
    total = 0.0
    count = 0

    def update(value: float) -> float:
        nonlocal total, count  # rebind the enclosing variables, not new locals
        total += value
        count += 1
        return total / count

    return update
