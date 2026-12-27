from functools import singledispatch


@singledispatch
def to_float(value: object) -> float | None:
    """Coerce a raw reading to float; None means 'missing'."""
    raise TypeError(f"cannot read a {type(value).__name__} as a number")


@to_float.register
def _(value: str) -> float | None:
    try:
        return float(value.strip().removesuffix("km/h"))
    except ValueError:  # "ERR", "", "n/a" ...
        return None


@to_float.register
def _(value: int | float) -> float | None:
    return float(value)
