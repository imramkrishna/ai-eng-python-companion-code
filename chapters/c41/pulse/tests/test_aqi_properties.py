from hypothesis import given
from hypothesis import strategies as st

from pulse.aqi import CATEGORIES, pm25_category

concentrations = st.floats(min_value=0, allow_nan=False)


@given(concentrations, concentrations)
def test_category_is_monotonic(a: float, b: float) -> None:
    low, high = sorted((a, b))
    rank = CATEGORIES.index
    assert rank(pm25_category(low)) <= rank(pm25_category(high))


@given(concentrations)
def test_every_value_gets_a_known_category(value: float) -> None:
    assert pm25_category(value) in CATEGORIES
