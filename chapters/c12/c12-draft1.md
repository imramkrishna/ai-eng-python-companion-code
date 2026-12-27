::: chapter 12 | Data | Efficient Data Processing | *Measure first, then make Pulse smaller, faster and columnar: dtypes, vectorization, streaming, Polars, DuckDB, Arrow and a partitioned Parquet lake.*

The Pulse dashboard was built on one year of data, and it was snappy. Then the product team asked for "the last ten years, so we can show the trend," and the nightly job that took two seconds started taking a minute. A teammate's notebook froze while running `df.apply(...)` across every row. Someone suggested renting a bigger server.

A bigger server is rarely the first answer. Ten years of hourly readings for five cities is 438,360 rows, which is small by modern standards, and every slowdown above came from *how* the data was processed rather than how much of it there was. A row-by-row loop that takes 30 seconds becomes a vectorized expression that takes 7 milliseconds. A 32 MB DataFrame becomes 13 MB by choosing honest dtypes. A query that parses a 24 MB CSV every time becomes a 10 ms scan of a partitioned Parquet folder.

This chapter is about those wins and, more importantly, how to find them. You will measure before you optimize, shrink memory with dtypes, replace loops with vectorized code and broadcasting, stream data that does not fit, and meet the modern columnar stack: Polars, DuckDB, Apache Arrow and Parquet. You will finish with a small, composable pipeline that turns raw Open-Meteo JSON into a partitioned Parquet lake.

:::syllabus
ENCT 325 — 3.4 Memory optimization · 3.6 Pipeline components (ingestion, transformation, storage)
:::

## What you will learn

- Measure wall time with `time.perf_counter` and `timeit`, and memory with `memory_usage(deep=True)`, `tracemalloc` and peak RSS, and know what each one cannot see.
- Cut DataFrame memory by more than half with downcasting, categoricals, nullable and Arrow-backed dtypes.
- Explain why vectorized NumPy code beats `apply` and loops by orders of magnitude, use broadcasting, and avoid needless copies under pandas 3's Copy-on-Write.
- Process data in chunks or streams, and use Polars (eager and lazy) and DuckDB on the same problem, with Arrow as the shared memory format.
- Build an ingestion → transformation → storage pipeline that writes Parquet partitioned by city and year, and choose between pandas, Polars, DuckDB and Spark.

## Measure first: time and memory

Optimization without measurement is guesswork, and guesses about performance are often wrong. Every section in this chapter follows one loop: write the obvious version, measure it, change one thing, measure again.

All examples use the ten-year Pulse dataset, synthetic but shaped exactly like Open-Meteo responses. Generate it once (Chapter 7 introduced the script):

```console title="Terminal"
$ uv run python scripts/make_sample_data.py --years 2016 2017 2018 2019 2020 \
    2021 2022 2023 2024 2025 --out bigdata
wrote 438,360 hourly rows for 5 cities to bigdata/
```

This writes `bigdata/pulse_hourly_2016_2025.csv` (24.2 MB) and 100 raw JSON files, a weather and an air-quality file per city per year.

### A measuring kit

`time.time()` can jump when the system clock is adjusted, and `time.process_time()` counts only CPU time; `time.perf_counter()` is the monotonic, high-resolution clock meant for timing code. The module below wraps it, `timeit` and `tracemalloc` into three helpers.

```python title="src/pulse/perf.py"
"""Measure before you optimize: timing, memory and dtype helpers for Pulse."""

import gc
import statistics
import time
import timeit
import tracemalloc
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from dataclasses import dataclass
from typing import Any

import pandas as pd


@contextmanager
def timer(label: str) -> Iterator[None]:
    """Print the wall-clock time of the enclosed block."""
    start = time.perf_counter()
    try:
        yield
    finally:
        elapsed = time.perf_counter() - start
        print(f"{label}: {elapsed * 1000:,.1f} ms")


@dataclass(frozen=True)
class BenchResult:
    label: str
    best: float  # seconds per call, fastest run
    median: float  # seconds per call, typical run
    runs: int

    def __str__(self) -> str:
        return (
            f"{self.label:<22} best {self.best * 1000:>9,.2f} ms"
            f"   median {self.median * 1000:>9,.2f} ms  ({self.runs} runs)"
        )


def bench(
    fn: Callable[[], Any], *, label: str = "", repeat: int = 5, number: int = 1
) -> BenchResult:
    """Time fn() `repeat` times, each run calling it `number` times."""
    timer_ = timeit.Timer(fn)
    timer_.timeit(number=1)  # warm-up: caches, lazy imports, page faults
    totals = timer_.repeat(repeat=repeat, number=number)
    per_call = [t / number for t in totals]
    return BenchResult(label, min(per_call), statistics.median(per_call), repeat)


def peak_memory(fn: Callable[[], Any]) -> tuple[Any, int]:
    """Run fn() and return (result, peak bytes allocated while it ran)."""
    gc.collect()
    tracemalloc.start()
    try:
        result = fn()
        _, peak = tracemalloc.get_traced_memory()
    finally:
        tracemalloc.stop()
    return result, peak
```

`timer` is a context manager (Chapter 3) for coarse one-off timings; its `finally` prints even if the block raises. `bench` hands a zero-argument callable to `timeit.Timer`, makes one untimed warm-up call, then reports the **best** run (the cost with least interference) and the **median** (what users typically see). Never trust a single run. `peak_memory` collects garbage first so earlier work does not pollute the traced peak.

:::tsmap In TypeScript terms
`time.perf_counter()` is `performance.now()` in seconds. `bench` is a miniature `tinybench` or `vitest bench`: warm up, repeat, report statistics. The nearest Node analogue of `tracemalloc` is sampling `process.memoryUsage().heapUsed` around a call, which is far coarser.
:::

Now point the kit at the ten-year CSV:

```python title="bench/measure.py"
from pathlib import Path

import pandas as pd
import pyarrow as pa

from pulse.perf import bench, peak_memory, timer

CSV = Path("bigdata/pulse_hourly_2016_2025.csv")

with timer("load 10 years"):
    df = pd.read_csv(CSV, parse_dates=["time"])

print(bench(lambda: df.groupby("city")["pm2_5"].mean(), label="groupby mean"))

_, peak = peak_memory(lambda: len(pd.read_csv(CSV, parse_dates=["time"])))
print(f"tracemalloc peak during read_csv: {peak / 1e6:.1f} MB")
print(f"memory_usage(deep=True):          {df.memory_usage(deep=True).sum() / 1e6:.1f}")
print(f"Arrow memory pool:                {pa.total_allocated_bytes() / 1e6:.1f} MB")
```

```output title="Output"
load 10 years: 375.4 ms
groupby mean           best     11.82 ms   median     12.15 ms  (5 runs)
tracemalloc peak during read_csv: 46.5 MB
memory_usage(deep=True):          31.6
Arrow memory pool:                7.1 MB
```

All timings in this chapter come from a shared two-core cloud machine, re-run two or three times; the numbers shown are representative. Yours will differ. The *ratios* between approaches are what transfer.

The finished DataFrame holds 31.6 MB, but reading it peaked at 46.5 MB of traced allocations because the parser holds temporary buffers. Peak memory, not final size, is what crashes a job.

:::underhood What tracemalloc can and cannot see
`tracemalloc` hooks Python's allocator. NumPy reports its buffers to it, but Apache Arrow allocates from its own pool. pandas 3 stores strings in Arrow, so the 7.1 MB of city names are invisible to `tracemalloc` and visible only through `pa.total_allocated_bytes()`. Polars and DuckDB also allocate outside Python. For an honest total, measure the process's peak resident set size (RSS), as the streaming section does.
:::

## Shrinking DataFrames with the right dtypes

Every pandas column is a typed array, and the default types are generous: 64-bit floats and integers whatever the data's range. Choosing smaller types is the cheapest optimization there is, because it makes *everything* after it faster too: less memory to allocate, less to move through CPU caches, less to serialize.

### Reading the default memory profile

`df.dtypes` shows the defaults: `datetime64[us]` for `time`, `str` for `city`, `int64` for humidity and `float64` for everything else. `df.memory_usage(deep=True)` attributes 7.1 MB to `city` and 3.51 MB to every other column: 8 bytes × 438,360 rows. Three facts stand out. Relative humidity is an integer from 12 to 100 stored in 64 bits. The weather values have one decimal place, so 64-bit floats with 15–16 significant digits are overkill. And `city` holds only five distinct strings repeated 87,672 times each.

:::version pandas 3 strings
pandas 3 infers the `str` dtype for text columns by default. It is backed by Arrow when PyArrow is installed: one contiguous buffer of UTF-8 bytes plus an offsets array. Under pandas 2, the same column was `object` dtype, an array of pointers to separate Python string objects. On this column the difference is dramatic: `object` costs 25.1 MB, `str` costs 7.1 MB. If you see `object` columns in pandas 3 code, something (often `astype(object)` or mixed types) forced them.
:::

### Choosing smaller types automatically

The function below picks the smallest safe dtype per column: `float32` for floats, the smallest integer type that holds the range, and categoricals for low-cardinality strings.

```python title="src/pulse/perf.py (continued)"
def optimize_dtypes(df: pd.DataFrame, max_card_ratio: float = 0.05) -> pd.DataFrame:
    """Return a copy of df using the smallest safe dtype for each column."""
    out = {}
    for name, col in df.items():
        if pd.api.types.is_float_dtype(col):
            out[name] = pd.to_numeric(col, downcast="float")
        elif pd.api.types.is_integer_dtype(col):
            kind = "unsigned" if col.min() >= 0 else "integer"
            out[name] = pd.to_numeric(col, downcast=kind)
        elif pd.api.types.is_string_dtype(col):
            # low-cardinality text becomes a category: small int codes + lookup
            if col.nunique() / max(len(col), 1) <= max_card_ratio:
                out[name] = col.astype("category")
            else:
                out[name] = col
        else:
            out[name] = col
    return pd.DataFrame(out, index=df.index)

```

`pd.to_numeric(..., downcast=...)` inspects the actual values, so it never overflows: humidity (12–100) gets `uint8`. A category stores each distinct value once plus a small integer code per row, a win only when values repeat; the cardinality ratio keeps free text out. A companion `memory_report(before, after)` in `perf.py` (see the companion code) tabulates dtypes and megabytes per column:

```python title="bench/dtypes_demo.py"
from pathlib import Path

import pandas as pd

from pulse.perf import memory_report, optimize_dtypes

pd.set_option("display.width", 88)
raw = pd.read_csv(Path("bigdata/pulse_hourly_2016_2025.csv"), parse_dates=["time"])
small = optimize_dtypes(raw)
print(memory_report(raw, small))
saved = 1 - small.memory_usage(deep=True).sum() / raw.memory_usage(deep=True).sum()
print(f"saved {saved:.0%}")
```

```output title="Output"
                              before           after  MB_before  MB_after
time                  datetime64[us]  datetime64[us]       3.51      3.51
city                             str        category       7.10      0.44
temperature_2m               float64         float32       3.51      1.75
relative_humidity_2m           int64           uint8       3.51      0.44
precipitation                float64         float32       3.51      1.75
wind_speed_10m               float64         float32       3.51      1.75
pm2_5                        float64         float32       3.51      1.75
pm10                         float64         float32       3.51      1.75
TOTAL                                                     31.65     13.15
saved 58%
```

A 58% reduction with no information lost: `float32` keeps about seven significant digits and every reading has at most four. At 500 stations the same ratio separates 3.2 GB from 1.3 GB, "fits on the laptop" from "does not."

### Declaring dtypes at read time

Optimizing after loading still pays the peak cost of the wide version. Declaring dtypes in `read_csv` avoids building it, and the multithreaded PyArrow parser is faster:

```python title="bench/read_options.py"
from pathlib import Path

import pandas as pd

from pulse.perf import bench

CSV = Path("bigdata/pulse_hourly_2016_2025.csv")
FLOATS = ["temperature_2m", "precipitation", "wind_speed_10m", "pm2_5", "pm10"]
DTYPES = {"city": "category", "relative_humidity_2m": "uint8"} | dict.fromkeys(
    FLOATS, "float32"
)
variants = {
    "C engine, defaults": dict(),
    "C engine, dtype=": dict(dtype=DTYPES),
    "pyarrow engine, dtype=": dict(dtype=DTYPES, engine="pyarrow"),
    "pyarrow backend": dict(engine="pyarrow", dtype_backend="pyarrow"),
}
for label, kwargs in variants.items():
    result = bench(
        lambda kw=kwargs: pd.read_csv(CSV, parse_dates=["time"], **kw),
        label=label, repeat=5,
    )
    mb = pd.read_csv(CSV, parse_dates=["time"], **kwargs).memory_usage(deep=True)
    print(f"{result}  {mb.sum() / 1e6:5.1f} MB")
```

```output title="Output"
C engine, defaults     best    214.71 ms   median    287.56 ms  (5 runs)   31.6 MB
C engine, dtype=       best    251.52 ms   median    297.89 ms  (5 runs)   13.2 MB
pyarrow engine, dtype= best     87.68 ms   median     93.57 ms  (5 runs)   13.2 MB
pyarrow backend        best     61.74 ms   median     78.60 ms  (5 runs)   30.1 MB
```

The `kw=kwargs` default argument freezes each dictionary into its lambda, avoiding Chapter 3's late-binding closure trap. The PyArrow engine with explicit dtypes is 2.5× faster and 58% smaller than the default.

`dtype_backend="pyarrow"` stores every column as an Arrow array (`double[pyarrow]`, `string[pyarrow]`). It reads fastest because nothing converts to NumPy, but it keeps 64-bit types. Its strengths are true missing values in every type and zero-copy hand-off to other Arrow tools.

### Nullable and Arrow dtypes for missing values

NumPy has no missing-value marker for integers, so one gap silently turns an integer column into `float64`. Nullable dtypes such as `Int16` and `Float32` (capitalized) add a boolean mask; Arrow dtypes such as `int16[pyarrow]` add a validity bitmap with one *bit* per value. The `pm2_5` column (8,137 missing hours) costs:

| dtype | bytes per value | MB for `pm2_5` | missing marker |
|---|---|---|---|
| `float64` | 8 | 3.51 | NaN |
| `float32` | 4 | 1.75 | NaN |
| `Float32` | 4 + 1 (mask) | 2.19 | `pd.NA` |
| `float32[pyarrow]` | 4 + 1/8 (bitmap) | 1.81 | `pd.NA` (null) |

For floats, NaN is a fine marker and `float32` wins. For integers with gaps, nullable booleans or text, use nullable or Arrow types rather than letting pandas promote to `float64` or `object`.

:::warning float32 leaks its rounding when you widen it
`float32` stores 73.8 as 73.80000305175781. NumPy compares a `float32` column with the Python float `73.8` in 32-bit precision, so filters still work, but `float(df["pm2_5"].iloc[0])`, a join with a `float64` column or a JSON export shows the tail. Downcast measurements, never keys or money.
:::

## Vectorization: why loops are slow

The second big lever is *how* you compute. Consider dew point, the temperature at which air becomes saturated, which forecasters use as a fog and comfort indicator. The Magnus formula computes it from temperature *T* (°C) and relative humidity *RH* (%): γ = ln(RH/100) + bT/(c + T), and dew point = cγ/(b − γ), with b = 17.62 and c = 243.12.

Here are four ways to compute it for all 438,360 rows, each verified to produce identical results before it is timed:

```python title="bench/vectorize.py"
import math
from pathlib import Path

import numpy as np
import pandas as pd

from pulse.perf import bench

CSV = Path("bigdata/pulse_hourly_2016_2025.csv")
df = pd.read_csv(CSV, parse_dates=["time"], engine="pyarrow")
B, C = 17.62, 243.12  # Magnus coefficients for water, -45..60 C


def dew_point(temp_c: float, rh: float) -> float:
    gamma = math.log(rh / 100) + B * temp_c / (C + temp_c)
    return C * gamma / (B - gamma)


def with_iterrows(d: pd.DataFrame) -> pd.Series:
    out = [dew_point(row["temperature_2m"], row["relative_humidity_2m"])
           for _, row in d.iterrows()]
    return pd.Series(out, index=d.index)


def with_apply(d: pd.DataFrame) -> pd.Series:
    return d.apply(
        lambda row: dew_point(row["temperature_2m"], row["relative_humidity_2m"]),
        axis=1,
    )


def with_zip(d: pd.DataFrame) -> pd.Series:
    temps = d["temperature_2m"].tolist()
    rhs = d["relative_humidity_2m"].tolist()
    return pd.Series([dew_point(t, h) for t, h in zip(temps, rhs)], index=d.index)


def vectorized(d: pd.DataFrame) -> pd.Series:
    t, rh = d["temperature_2m"], d["relative_humidity_2m"]
    gamma = np.log(rh / 100) + B * t / (C + t)
    return C * gamma / (B - gamma)


expected = vectorized(df)
for fn, repeat in [(with_iterrows, 2), (with_apply, 2), (with_zip, 5),
                   (vectorized, 20)]:
    pd.testing.assert_series_equal(fn(df), expected, check_names=False)
    print(bench(lambda f=fn: f(df), label=fn.__name__, repeat=repeat))
```

```output title="Output"
with_iterrows          best 31,534.43 ms   median 34,049.20 ms  (2 runs)
with_apply             best  5,522.85 ms   median  6,922.39 ms  (2 runs)
with_zip               best    202.18 ms   median    267.11 ms  (5 runs)
vectorized             best      6.50 ms   median     12.85 ms  (20 runs)
```

```figure src="figures/c12-vectorize.png" caption="Four ways to compute dew point for ten years of Pulse data. Each step down the list removes a layer of per-row Python work; note the log scale." width="88%"
```

The vectorized version is about **5,000 times faster** than `iterrows` and 850 times faster than `apply(axis=1)`, and it is also the shortest and most readable. The `assert_series_equal` call is not decoration: a benchmark comparing functions that return different answers is worthless.

:::underhood Where the time goes
`iterrows` builds a brand-new `Series` object for every row, with an index and dtype inference, then looks values up by label: hundreds of Python operations per row. `apply(axis=1)` avoids some of that bookkeeping but still constructs a row object and calls your lambda 438,360 times. The `zip` version drops pandas from the loop entirely and works on plain Python floats, which is why it is 25× faster than `apply`, yet it still executes bytecode, boxes every result into a heap-allocated `float`, and dispatches `math.log` per value. The vectorized version makes about a dozen calls in total. Each one runs a tight compiled loop over a contiguous buffer of raw doubles, with no type checks per element, and lets the CPU use SIMD instructions that process several values per cycle.
:::

The rule of thumb: an operation expressed on whole columns runs in C; an operation expressed per row runs in Python. Reach for `apply` only when no columnar expression exists, and even then try the `zip`-over-lists pattern first.

### Vectorizing conditional logic

Branches look like they need loops. Chapter 3's `pm25_category` maps one reading to a US EPA category with a chain of comparisons. The excerpt below reuses the frame `df` from the full script, loaded with this chapter's compact dtypes. Applying a scalar function with `Series.map` works, but `pd.cut` does the same binning in one vectorized call and returns an ordered categorical:

```python title="bench/aqi_and_copies.py (excerpt)"
EDGES = [-np.inf, 9.0, 35.4, 55.4, 125.4, 225.4, np.inf]
LABELS = ["Good", "Moderate", "USG", "Unhealthy", "Very Unhealthy", "Hazardous"]


def category_scalar(value: float) -> str | None:
    if value != value:  # NaN is the only float not equal to itself
        return None
    for upper, label in zip(EDGES[1:], LABELS):
        if value <= upper:
            return label
    raise AssertionError("unreachable")


def with_map(s: pd.Series) -> pd.Series:
    return s.map(category_scalar)


def with_cut(s: pd.Series) -> pd.Series:
    return pd.cut(s, bins=EDGES, labels=LABELS, right=True)


a, b = with_map(df["pm2_5"]), with_cut(df["pm2_5"])
assert (a.fillna("NA") == b.astype(object).fillna("NA")).all()
print(bench(lambda: with_map(df["pm2_5"]), label="Series.map(scalar)", repeat=3))
print(bench(lambda: with_cut(df["pm2_5"]), label="pd.cut", repeat=10))
print(f"labels as str: {a.memory_usage(deep=True) / 1e6:.2f} MB | "
      f"as {b.dtype.name}: {b.memory_usage(deep=True) / 1e6:.2f} MB")
```

```output title="Output"
Series.map(scalar)     best    147.20 ms   median    216.75 ms  (3 runs)
pd.cut                 best      5.70 ms   median      5.88 ms  (10 runs)
labels as str: 6.54 MB | as category: 0.44 MB
```

`right=True` makes each bin include its upper edge, matching the EPA table (9.0 is still Good; "USG" abbreviates Unhealthy for Sensitive Groups). The assertion first proves both versions agree (filling missing values on both sides, since a missing reading has no category). `pd.cut` is 25× faster, and its categorical result uses 0.44 MB instead of 6.5 MB for a column of label strings. For arbitrary conditions that are not ranges, `np.select(conditions, choices, default=...)` plays the same role, and `np.where` handles the two-way case.

## Broadcasting and copies

Vectorization extends beyond single columns. NumPy **broadcasting** lets arrays of different shapes combine without loops or explicit tiling, and pandas 3's **Copy-on-Write** decides when data is actually duplicated. Both determine how much work and memory an expression costs.

### Broadcasting: a diurnal profile in three lines

Temperature has a strong daily cycle. To find unusual hours, compare each reading with the typical value *for that hour of day*. Hourly data for one city reshapes naturally into a matrix with one row per day and one column per hour:

```python title="bench/broadcast.py"
from pathlib import Path

import numpy as np
import pandas as pd

CSV = Path("bigdata/pulse_hourly_2016_2025.csv")
df = pd.read_csv(CSV, parse_dates=["time"], engine="pyarrow")
ktm = df[df["city"] == "Kathmandu"].set_index("time")["temperature_2m"]
ktm = ktm.interpolate(limit=3)

temps = ktm.to_numpy().reshape(-1, 24)  # one row per day, one column per hour
profile = np.nanmean(temps, axis=0)  # shape (24,): the mean diurnal cycle
anomaly = temps - profile  # (3653, 24) - (24,) broadcasts across every day
print("temps", temps.shape, "| profile", profile.shape, "| anomaly", anomaly.shape)
print("profile 02:00 / 14:00:", profile[[2, 14]].round(1))
day = np.nanargmax(np.nanmean(anomaly, axis=1))
print("warmest day vs its usual hours:", ktm.index[day * 24].date(),
      f"{np.nanmean(anomaly[day]):+.1f} C")

# z-scores per hour of day: column means and stds broadcast down the rows
z = (temps - profile) / np.nanstd(temps, axis=0)
print("share of hours with |z| > 2:", f"{np.nanmean(np.abs(z) > 2):.1%}")
```

```output title="Output"
temps (3653, 24) | profile (24,) | anomaly (3653, 24)
profile 02:00 / 14:00: [14.2 22.8]
warmest day vs its usual hours: 2018-07-24 +9.4 C
share of hours with |z| > 2: 0.1%
```

`reshape(-1, 24)` is free: it reinterprets the same buffer with new dimensions, and `-1` means "work this out" (3,653 days). It only works because the series is complete and ordered, which is why we checked the shape. `axis=0` collapses rows, leaving one mean per hour.

The key line is `temps - profile`. NumPy compares shapes from the right: `(3653, 24)` and `(24,)` agree on the last dimension, and the missing leading dimension is treated as 1, then *stretched* to 3,653 without copying `profile`. The rules are short: align shapes on the right; each pair of dimensions must be equal or one of them must be 1. Want to subtract a per-*day* mean instead? That has shape `(3653,)`, which does not align with 24, so you write `temps - daily[:, None]`, giving it shape `(3653, 1)`.

### Copy-on-Write: lazy copies, no chained assignment

In pandas 2, whether an operation returned a view or a copy was famously hard to predict, so defensive programmers sprinkled `.copy()` everywhere. pandas 3 makes Copy-on-Write (CoW) the only behavior: every derived object *behaves* as a copy, but the data is physically copied only when one side is modified. That changes which habits are fast:

```python title="bench/cow.py"
import warnings
from pathlib import Path

import numpy as np
import pandas as pd

from pulse.perf import peak_memory

CSV = Path("bigdata/pulse_hourly_2016_2025.csv")
df = pd.read_csv(CSV, parse_dates=["time"], engine="pyarrow")

_, eager = peak_memory(lambda: df.copy())
lazy_df, lazy = peak_memory(
    lambda: df.rename(columns={"pm2_5": "pm25"}).reset_index(drop=True)
)
print(f"df.copy():            {eager / 1e6:6.1f} MB allocated")
print(f"rename + reset_index: {lazy / 1e6:6.1f} MB allocated")
print("shares memory:", np.shares_memory(lazy_df["pm25"].to_numpy(),
                                         df["pm2_5"].to_numpy()))

lazy_df.loc[0, "pm25"] = -1.0  # first write copies just this column
print("after write:", np.shares_memory(lazy_df["pm25"].to_numpy(),
                                       df["pm2_5"].to_numpy()),
      "| original untouched:", df.loc[0, "pm2_5"])

with warnings.catch_warnings(record=True) as caught:
    warnings.simplefilter("always")
    df[df["city"] == "Kathmandu"]["pm2_5"] = 0.0  # chained assignment
print(caught[0].category.__name__, "| zeros written:", (df["pm2_5"] == 0).sum())
df.loc[df["city"] == "Kathmandu", "pm2_5"] = df["pm2_5"].clip(upper=500)
```

```output title="Output"
df.copy():              24.6 MB allocated
rename + reset_index:    0.0 MB allocated
shares memory: True
after write: False | original untouched: 73.8
ChainedAssignmentError | zeros written: 0
```

Three lessons are in that output. First, `rename` and `reset_index` returned a new DataFrame without copying a byte; methods that only change labels are now nearly free, so method chains cost far less than they used to. Second, an explicit `.copy()` really does duplicate all 24.6 MB of NumPy-backed columns, so defensive copies are pure waste under CoW. Third, the first write into `lazy_df` copied only the one column being written, and the original stayed intact.

The last experiment is the classic bug. `df[mask]["pm2_5"] = 0.0` writes into a temporary object that is thrown away; pandas 3 emits a `ChainedAssignmentError` warning and, as the count shows, the original is unchanged. Do the selection and assignment in one `.loc` call, as the final line does.

## Chunked and streaming processing

Sometimes the data simply does not fit in memory, or will not once the project grows. Chapter 7 introduced reading a CSV in chunks. Here we look at the part that is easy to get wrong, combining partial results, and compare the peak memory of four strategies honestly.

### Combinable aggregates

The rule is that each chunk must produce **partial aggregates that can be merged**. Sums, counts, minima and maxima merge; means do not, because the mean of chunk means is wrong whenever chunks contain different numbers of rows for a group. So you carry sums and counts and divide at the end. (Medians and quantiles do not merge exactly at all; use an engine that handles them, or an approximate sketch.)

The script below runs one strategy per process and reports the process's peak RSS, which captures NumPy, Arrow, Polars and DuckDB allocations alike:

```python title="bench/peak_rss.py"
"""Run one aggregation strategy and report its peak resident memory.

Usage: python bench/peak_rss.py {pandas,chunked,polars,duckdb}
"""

import resource
import sys
import time
from pathlib import Path

CSV = Path("bigdata/pulse_hourly_2016_2025.csv")


def pandas_full():
    import pandas as pd

    df = pd.read_csv(CSV, parse_dates=["time"])
    year = df["time"].dt.year.rename("year")
    return df.groupby(["city", year])["pm2_5"].mean()


def pandas_chunked():
    import pandas as pd

    partials = []
    for chunk in pd.read_csv(CSV, usecols=["time", "city", "pm2_5"],
                             parse_dates=["time"], chunksize=50_000):
        year = chunk["time"].dt.year.rename("year")
        # sums and counts combine across chunks; means do not
        partials.append(chunk.groupby(["city", year])["pm2_5"].agg(["sum", "count"]))
    totals = pd.concat(partials).groupby(level=["city", "year"]).sum()
    return totals["sum"] / totals["count"]


def polars_lazy():
    import polars as pl

    return (
        pl.scan_csv(CSV, try_parse_dates=True)
        .group_by("city", pl.col("time").dt.year().alias("year"))
        .agg(pl.col("pm2_5").mean())
        .collect(engine="streaming")
    )


def duckdb_sql():
    import duckdb

    return duckdb.sql(f"""
        SELECT city, year(time) AS year, avg(pm2_5) AS pm2_5
        FROM read_csv('{CSV}') GROUP BY ALL
    """).fetchall()


STRATEGIES = {"pandas": pandas_full, "chunked": pandas_chunked,
              "polars": polars_lazy, "duckdb": duckdb_sql}

if __name__ == "__main__":
    name = sys.argv[1]
    start = time.perf_counter()
    result = STRATEGIES[name]()
    elapsed = time.perf_counter() - start
    peak_mb = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024  # KiB on Linux
    print(f"{name:<8} {len(result):>3} groups  {elapsed * 1000:7,.0f} ms"
          f"  peak RSS {peak_mb:6.0f} MB")
```

```console title="Terminal"
$ for s in pandas chunked polars duckdb; do uv run python bench/peak_rss.py $s; done
pandas    50 groups    1,068 ms  peak RSS    187 MB
chunked   50 groups      979 ms  peak RSS    146 MB
polars    50 groups      850 ms  peak RSS     96 MB
duckdb    50 groups      510 ms  peak RSS     99 MB
```

Imports run inside each function so a process loads only one library; the timings include those imports, which is why they are larger than earlier numbers. `ru_maxrss` is the high-water mark of the whole process (in KiB on Linux, bytes on macOS). Importing the library alone costs 98 MB for pandas, 45 MB for Polars and 36 MB for DuckDB on this machine, so the memory attributable to the *work* is roughly 89 MB for full pandas, 48 MB for chunked pandas, 51 MB for Polars and 63 MB for DuckDB.

Chunked pandas cuts working memory nearly in half here, and its peak stays flat as the file grows, because only one 50,000-row chunk plus a tiny partials list is alive at a time. The other two lines are the more interesting result: Polars' streaming engine and DuckDB both stream internally, in a fraction of the code, and they also handle the non-combinable cases (quantiles, distinct counts, joins) that make hand-written chunk loops painful. Hand-rolled chunking remains the right tool when each chunk needs custom Python work, such as calling an API or a model per batch.

## Polars: expressions, eager and lazy

Polars is a DataFrame library written in Rust on top of Arrow memory. It feels familiar after pandas, but its central idea is different: instead of calling methods that compute immediately, you compose **expressions** (`pl.col("pm2_5").mean()`), descriptions of computations that the engine can plan, parallelize and optimize. Polars has no index, uses strict types, and runs multithreaded by default.

### The eager API

`pl.read_csv` loads data immediately, like pandas. Here is a winter air-quality summary per city:

```python title="bench/polars_demo.py"
from pathlib import Path

import polars as pl

CSV = Path("bigdata/pulse_hourly_2016_2025.csv")
pl.Config.set_tbl_width_chars(88)

# Eager: runs each step immediately, like pandas
df = pl.read_csv(CSV, try_parse_dates=True)

winter = (
    df.filter(pl.col("time").dt.month().is_in([12, 1, 2]))
    .group_by("city")
    .agg(
        pm25_mean=pl.col("pm2_5").mean(),
        pm25_p95=pl.col("pm2_5").quantile(0.95),
        bad_hours=(pl.col("pm2_5") > 55.4).sum(),
    )
    .sort("pm25_mean", descending=True)
)
print(winter)
```

```output title="Output"
shape: (5, 4)
┌────────────┬────────────┬──────────┬───────────┐
│ city       ┆ pm25_mean  ┆ pm25_p95 ┆ bad_hours │
│ ---        ┆ ---        ┆ ---      ┆ ---       │
│ str        ┆ f64        ┆ f64      ┆ u32       │
╞════════════╪════════════╪══════════╪═══════════╡
│ Biratnagar ┆ 103.872683 ┆ 161.3    ┆ 20490     │
│ Bharatpur  ┆ 94.505446  ┆ 148.0    ┆ 19920     │
│ Kathmandu  ┆ 80.292153  ┆ 124.7    ┆ 18305     │
│ Dharan     ┆ 66.704109  ┆ 103.8    ┆ 14706     │
│ Pokhara    ┆ 46.146438  ┆ 71.2     ┆ 4813      │
└────────────┴────────────┴──────────┴───────────┘
```

Each keyword in `agg` names an output column. `(pl.col("pm2_5") > 55.4).sum()` counts hours above the Unhealthy-for-Sensitive-Groups threshold by summing a boolean expression, the same trick you would use in NumPy. Because the three aggregations are independent expressions, Polars can compute them in parallel per group. Null `pm2_5` values are skipped by `mean` and `quantile`, as pandas skips NaN.

:::tsmap In TypeScript terms
Polars expressions resemble a query builder such as Drizzle or Knex: `pl.col("pm2_5").mean()` builds a description, the way `sql`avg(${t.pm25})`` does, and nothing runs until an executor receives it. The lazy API below goes further, like an ORM that compiles your whole chain into one optimized SQL statement before sending it.
:::

### The lazy API and the query optimizer

`pl.scan_csv` returns a `LazyFrame`: a plan, not data. You add steps, and nothing is read until `.collect()`. Meanwhile `.explain()` shows the plan *after* the optimizer has rewritten it:

```python title="bench/polars_demo.py (continued)"
# Lazy: build a plan, let the optimizer rewrite it, then run it
plan = (
    pl.scan_csv(CSV, try_parse_dates=True)
    .with_columns(year=pl.col("time").dt.year())
    .filter(pl.col("city") == "Kathmandu")
    .group_by("year")
    .agg(pl.col("pm2_5").mean().round(1).alias("pm25_mean"))
    .sort("year")
)
print(plan.explain())
print(plan.collect().head(3))
```

```output title="Output"
SORT BY [col("year")]
  AGGREGATE[maintain_order: false]
    [col("pm2_5").mean().round().alias("pm25_mean")] BY [col("year")]
    FROM
    simple π 2/2 ["year", "pm2_5"]
       WITH_COLUMNS:
       [col("time").dt.year().alias("year")] 
        simple π 2/2 ["time", "pm2_5"]
          Csv SCAN [bigdata/pulse_hourly_2016_2025.csv]
          PROJECT 3/8 COLUMNS
          SELECTION: col("city") == "Kathmandu"
          ESTIMATED ROWS: 432489
shape: (3, 2)
┌──────┬───────────┐
│ year ┆ pm25_mean │
│ ---  ┆ ---       │
│ i32  ┆ f64       │
╞══════╪═══════════╡
│ 2016 ┆ 34.4      │
│ 2017 ┆ 34.0      │
│ 2018 ┆ 34.3      │
└──────┴───────────┘
```

Read the plan from the bottom up. Two optimizations happened without you asking:

- **Projection pushdown** (`PROJECT 3/8 COLUMNS`): the query uses only `time`, `city` and `pm2_5`, so the CSV reader parses just those three of eight columns.
- **Predicate pushdown** (`SELECTION: col("city") == "Kathmandu"`): the filter written *after* `with_columns` was moved into the scan itself, so rows for other cities are discarded as they are read, before the year is computed for them.

The `π` lines are projections (the symbol comes from relational algebra). In pandas you would have to apply both optimizations by hand with `usecols=` and careful ordering; with a lazy engine you write the query in the order that reads best and let the optimizer reorder it. That is the single most important reason to prefer `scan_*` over `read_*` in Polars pipelines.

### The same aggregation in pandas, Polars and DuckDB

To compare engines fairly, load the data first and time only the computation: monthly mean and 95th percentile of PM2.5 per city, 60 groups.

```python title="bench/engines.py"
from pathlib import Path

import duckdb
import pandas as pd
import polars as pl

from pulse.perf import bench

CSV = Path("bigdata/pulse_hourly_2016_2025.csv")
pdf = pd.read_csv(CSV, parse_dates=["time"], engine="pyarrow")
pldf = pl.read_csv(CSV, try_parse_dates=True)


def with_pandas() -> pd.DataFrame:
    month = pdf["time"].dt.month.rename("month")
    return (
        pdf.groupby(["city", month])["pm2_5"]
        .agg(mean="mean", p95=lambda s: s.quantile(0.95))
        .reset_index()
    )


def with_polars() -> pl.DataFrame:
    return pldf.group_by("city", pl.col("time").dt.month().alias("month")).agg(
        mean=pl.col("pm2_5").mean(), p95=pl.col("pm2_5").quantile(0.95)
    )


def with_duckdb() -> pd.DataFrame:
    # DuckDB finds the local pandas DataFrame `pdf` by its variable name
    return duckdb.sql("""
        SELECT city, month(time) AS month,
               avg(pm2_5) AS mean, quantile_cont(pm2_5, 0.95) AS p95
        FROM pdf GROUP BY ALL
    """).df()


for fn in (with_pandas, with_polars, with_duckdb):
    print(bench(fn, label=fn.__name__, repeat=7))
```

```output title="Output"
with_pandas            best     93.46 ms   median    102.61 ms  (7 runs)
with_polars            best     50.83 ms   median     60.08 ms  (7 runs)
with_duckdb            best     54.29 ms   median     58.18 ms  (7 runs)
```

Across three runs, pandas landed between 93 and 115 ms and Polars and DuckDB between 37 and 57 ms: roughly a 2× advantage on this two-core machine. That is far less dramatic than the loop-versus-vectorized gap, and it should calibrate your expectations. pandas is already vectorized; the columnar engines win by using every core, by avoiding intermediate copies, and through their optimizers, and their lead grows with more cores, more data and longer query chains. On 438,000 rows, all three are fast enough. Switch engines when a profile says so, not by reflex.

## DuckDB and Apache Arrow

DuckDB is an in-process analytical SQL database: `pip install duckdb`, no server, no configuration, the same role SQLite plays for transactional workloads. It is columnar, vectorized and multithreaded, and it can query files and in-memory DataFrames directly. You saw it query the pandas variable `pdf` above by name, a feature called a *replacement scan*. It can just as easily treat a file path as a table:

```pycon
>>> import duckdb
>>> rel = duckdb.sql(
...     "SELECT city, count(*) AS hours FROM 'bigdata/pulse_hourly_2016_2025.csv' "
...     "GROUP BY city ORDER BY city"
... )
>>> rel.fetchall()
[('Bharatpur', 87672), ('Biratnagar', 87672), ('Dharan', 87672),
 ('Kathmandu', 87672), ('Pokhara', 87672)]
```

`duckdb.sql` returns a *relation*, a lazy query object like a Polars `LazyFrame`. Converting it runs the query: `.fetchall()` gives Python tuples, `.df()` a pandas DataFrame, `.pl()` a Polars DataFrame, and printing it renders a preview table.

:::version DuckDB 2.0
The installed DuckDB 2.0 removed `fetchone()` from relations, because a relation keeps no result between calls and each call would rerun the query. Use `rel.fetchall()`, `rel.limit(1).fetchall()`, or a connection's `execute(...).fetchone()` for cursor-style access. Older tutorials that call `duckdb.sql(...).fetchone()` fail with an `AttributeError` that suggests the replacement.
:::

### Arrow: the format everyone shares

How can DuckDB read a pandas or Polars DataFrame without copying it, and Polars hand data to pandas almost for free? The answer is **Apache Arrow**, a language-independent specification for columnar data in memory. Polars stores its columns as Arrow arrays, DuckDB reads and writes Arrow natively, pandas uses it for its default strings and `dtype_backend="pyarrow"`, and Parquet files map onto it directly. When two libraries agree on the bytes, exchanging data means passing pointers.

```ascii caption="An Arrow float64 column with nulls: a validity bitmap plus a contiguous values buffer."
 pm2_5 (float64, length 438,360, null_count 8,137)

 validity bitmap   1 1 1 0 1 1 ...   one bit per row: 1 = present, 0 = null
                   54,795 bytes

 values buffer     73.8 | 81.2 | 79.5 | ???? | 66.1 | 70.4 | ...
                   8 bytes per row, contiguous: 3,506,880 bytes
                   (slots under a 0 bit hold arbitrary bytes and are ignored)
```

The program below makes that layout visible and moves one table through all three libraries:

```python title="bench/arrow_demo.py"
from pathlib import Path

import duckdb
import pandas as pd
import polars as pl
import pyarrow as pa

CSV = Path("bigdata/pulse_hourly_2016_2025.csv")
pldf = pl.read_csv(CSV, try_parse_dates=True).rechunk()  # one contiguous chunk

readings: pa.Table = pldf.to_arrow()  # Polars -> Arrow
pm = readings.column("pm2_5").chunk(0)
print(pm.type, "| nulls:", pm.null_count, "| buffers:", len(pm.buffers()))
validity, values = pm.buffers()
print(f"validity bitmap {validity.size:>9,} bytes  values {values.size:>9,} bytes")

back = pl.from_arrow(readings)  # Arrow -> Polars
same = back["pm2_5"].to_arrow().buffers()[1].address == values.address
print("Polars <- Arrow reuses the buffer:", same)

pdf = readings.to_pandas(types_mapper=pd.ArrowDtype)  # Arrow-backed pandas
print(pdf["city"].dtype, "|", pdf["pm2_5"].dtype)

# DuckDB scans the Arrow table in place, no copy
top = duckdb.sql("""
    SELECT city, round(avg(pm2_5), 1) AS pm25
    FROM readings GROUP BY city ORDER BY pm25 DESC LIMIT 2
""")
print(top.pl())
```

```output title="Output"
double | nulls: 8137 | buffers: 2
validity bitmap    54,795 bytes  values 3,506,880 bytes
Polars <- Arrow reuses the buffer: True
large_string[pyarrow] | double[pyarrow]
shape: (2, 2)
┌────────────┬──────┐
│ city       ┆ pm25 │
│ ---        ┆ ---  │
│ str        ┆ f64  │
╞════════════╪══════╡
│ Biratnagar ┆ 42.0 │
│ Bharatpur  ┆ 38.9 │
└────────────┴──────┘
```

The buffers match the diagram exactly: 438,360 bits round up to 54,795 bytes of validity bitmap, and 438,360 × 8 bytes of values. Comparing buffer *addresses* proves the round trip from Arrow back to Polars copied nothing. `types_mapper=pd.ArrowDtype` keeps the pandas columns Arrow-backed instead of converting them to NumPy. Finally, DuckDB found the Arrow table through the Python variable `readings` (a variable named `table` would collide with a SQL keyword) and returned its answer as Polars. One dataset, three engines, no serialization.

`rechunk()` matters for the demonstration only: Polars may build a column from several chunks while reading in parallel, and Arrow represents that as a `ChunkedArray`. Real code rarely needs to care, because every Arrow consumer handles chunked columns.

## Parquet lakes and pipeline components

CSV is a fine interchange format and a poor working format: it is text that must be parsed on every read, it stores no types, and to read one column you must scan all of them. **Parquet** stores data by column, with types, compression and per-chunk statistics (min/max) that let readers skip data. Chapter 7 compared the two formats; here we organize Parquet for fast queries and then build the pipeline that produces it.

### Partitioning by city and year

A *partitioned* dataset splits rows into folders by the values of a few columns, using the Hive naming convention `column=value`:

```text title="data/lake/"
data/lake/
├── city=Bharatpur/
│   ├── year=2016/00000000.parquet
│   ├── ...
│   └── year=2025/00000000.parquet
├── city=Biratnagar/ ...
├── city=Dharan/ ...
├── city=Kathmandu/ ...
└── city=Pokhara/ ...
```

Engines turn those folder names back into `city` and `year` columns. Better, a filter on them (`WHERE city = 'Kathmandu'`) lets the engine skip whole folders without opening a file: **partition pruning**. Pick partition columns that queries filter on and that have modest cardinality. City × year gives 50 files of roughly 100 KB here; partitioning by hour would produce 87,600 tiny files and make everything slower.

### The pipeline: ingestion, transformation, storage

Every data pipeline, from a cron script to a cloud platform, decomposes into the same three components. **Ingestion** gets raw data in and into a uniform shape. **Transformation** cleans, types and enriches it. **Storage** writes it somewhere durable in a form optimized for its readers. Keeping them separate, with small interfaces between them, is what lets you swap the Open-Meteo files for the live API, or Parquet for Postgres, without rewriting the rest.

```dot caption="The Pulse lake pipeline: three components joined by a LazyFrame." maxh="80mm"
  rankdir=LR;
  raw [label="raw JSON\nweather + air\n100 files", @io];
  src [label="Ingestion\nOpenMeteoRawSource", @tool];
  tr [label="Transformation\nparse_and_type\nadd_aqi_category\nadd_partition_keys", @tool];
  sink [label="Storage\nPartitionedParquetSink", @tool];
  lake [label="data/lake/\ncity=*/year=*", @data];
  q [label="Polars / DuckDB\nqueries", @term];
  raw -> src -> tr -> sink -> lake -> q;
```

The implementation follows. Each component is defined by a small `Protocol` (Chapter 4), transforms are plain functions from `LazyFrame` to `LazyFrame`, and a `Pipeline` dataclass composes them:

```python title="src/pulse/lake.py"
"""Ingestion -> transformation -> storage components for the Pulse Parquet lake.

Run:  uv run python -m pulse.lake bigdata/raw/openmeteo data/lake
"""

from __future__ import annotations

import json
import shutil
import sys
import time
from collections.abc import Callable, Iterable
from dataclasses import dataclass, field
from pathlib import Path
from typing import Protocol

import polars as pl

WEATHER = ["temperature_2m", "relative_humidity_2m", "precipitation", "wind_speed_10m"]
AIR = ["pm2_5", "pm10"]
AQI_EDGES = [9.0, 35.4, 55.4, 125.4, 225.4]
AQI_LABELS = ["Good", "Moderate", "USG", "Unhealthy", "Very Unhealthy", "Hazardous"]

Transform = Callable[[pl.LazyFrame], pl.LazyFrame]


class Source(Protocol):
    def read(self) -> pl.LazyFrame: ...


class Sink(Protocol):
    def write(self, frame: pl.LazyFrame) -> int: ...


# --- ingestion ---------------------------------------------------------------
def _hourly_frame(path: Path) -> pl.DataFrame:
    payload = json.loads(path.read_text(encoding="utf-8"))
    return pl.DataFrame(payload["hourly"], infer_schema_length=None)


@dataclass(frozen=True)
class OpenMeteoRawSource:
    """Reads weather_<city>_<year>.json + air_<city>_<year>.json file pairs."""

    raw_dir: Path

    def pairs(self) -> Iterable[tuple[str, Path, Path]]:
        for weather in sorted(self.raw_dir.glob("weather_*_*.json")):
            _, city, _year = weather.stem.split("_")
            air = weather.with_name(weather.name.replace("weather_", "air_", 1))
            if not air.exists():
                raise FileNotFoundError(f"missing air-quality file for {weather.name}")
            yield city.title(), weather, air

    def read(self) -> pl.LazyFrame:
        frames = [
            _hourly_frame(weather)
            .join(_hourly_frame(air), on="time", how="left")
            .with_columns(city=pl.lit(city))
            for city, weather, air in self.pairs()
        ]
        if not frames:
            raise FileNotFoundError(f"no Open-Meteo files in {self.raw_dir}")
        return pl.concat(frames, how="diagonal_relaxed").lazy()


# --- transformation ----------------------------------------------------------
def parse_and_type(lf: pl.LazyFrame) -> pl.LazyFrame:
    return lf.select(
        pl.col("time").str.to_datetime("%Y-%m-%dT%H:%M"),
        pl.col("city").cast(pl.Categorical),
        pl.col("temperature_2m", "precipitation", "wind_speed_10m").cast(pl.Float32),
        pl.col("relative_humidity_2m").cast(pl.UInt8),
        pl.col(*AIR).cast(pl.Float32),
    )


def add_aqi_category(lf: pl.LazyFrame) -> pl.LazyFrame:
    return lf.with_columns(
        aqi_category=pl.col("pm2_5").bin_intervals(
            AQI_EDGES, labels=AQI_LABELS, right_closed=True  # EPA: (9.0, 35.4]
        )
    )


def add_partition_keys(lf: pl.LazyFrame) -> pl.LazyFrame:
    return lf.with_columns(year=pl.col("time").dt.year())


DEFAULT_TRANSFORMS: list[Transform] = [parse_and_type, add_aqi_category,
                                       add_partition_keys]


# --- storage -----------------------------------------------------------------
@dataclass(frozen=True)
class PartitionedParquetSink:
    """Writes hive-style city=<name>/year=<yyyy>/ partitions, replacing old ones."""

    root: Path
    partition_by: tuple[str, ...] = ("city", "year")

    def write(self, frame: pl.LazyFrame) -> int:
        df = frame.sort("city", "time").collect()
        tmp = self.root.with_name(self.root.name + ".tmp")
        shutil.rmtree(tmp, ignore_errors=True)
        df.write_parquet(tmp, partition_by=list(self.partition_by))
        shutil.rmtree(self.root, ignore_errors=True)
        tmp.rename(self.root)  # readers never see a half-written lake
        return df.height


# --- composition -------------------------------------------------------------
@dataclass
class Pipeline:
    source: Source
    sink: Sink
    transforms: list[Transform] = field(default_factory=lambda: DEFAULT_TRANSFORMS)

    def run(self) -> int:
        frame = self.source.read()
        for step in self.transforms:
            frame = frame.pipe(step)
        return self.sink.write(frame)


def main(argv: list[str]) -> None:
    raw_dir, lake_dir = Path(argv[0]), Path(argv[1])
    start = time.perf_counter()
    rows = Pipeline(OpenMeteoRawSource(raw_dir), PartitionedParquetSink(lake_dir)).run()
    files = sorted(lake_dir.rglob("*.parquet"))
    size_mb = sum(f.stat().st_size for f in files) / 1e6
    print(f"wrote {rows:,} rows to {len(files)} files ({size_mb:.1f} MB) "
          f"in {time.perf_counter() - start:.1f} s")


if __name__ == "__main__":
    main(sys.argv[1:])
```

The design choices worth calling out:

- **Ingestion normalizes shape, nothing more.** `_hourly_frame` turns the Open-Meteo `hourly` object, a dict of equal-length lists, directly into a DataFrame. JSON `null` becomes a Polars null. `infer_schema_length=None` makes Polars scan every value before choosing a type, so a column that starts with nulls is not mistyped. The weather-air pair is joined on `time` with a `left` join so a missing air-quality hour never drops a weather row.
- **The source fails loudly.** A weather file without its air partner, or an empty directory, raises `FileNotFoundError` immediately instead of producing a silently incomplete lake.
- **Transforms are pure functions on a `LazyFrame`.** They can be unit-tested with a three-row frame, reordered, or extended by appending to the list; `frame.pipe(step)` is just `step(frame)` written as a chain. Because everything stays lazy until the sink calls `collect()`, Polars optimizes across all steps at once. `parse_and_type` applies this chapter's dtype lessons at the source: `Float32`, `UInt8` and `Categorical`.
- **The sink writes atomically.** It writes to `data/lake.tmp`, then swaps directories, so a crash mid-write never leaves readers with half a lake; `rename` within one filesystem is atomic. Re-running the pipeline replaces the lake, which makes it idempotent, a property Chapter 17 builds on.

:::version Polars 2 binning
Polars 2.x deprecated `Expr.cut` in favor of `Expr.bin_intervals`, which the installed version marks experimental. Pass `right_closed=True` for EPA-style `(lower, upper]` bins. The result is an `Enum`, Polars' fixed-category type, which keeps the six labels in their logical order. If your Polars version lacks `bin_intervals`, `cut` with the same breakpoints and labels gives the same answer.
:::

Run it twice and inspect the result:

```console title="Terminal"
$ uv run python -m pulse.lake bigdata/raw/openmeteo data/lake
wrote 438,360 rows to 50 files (5.7 MB) in 1.9 s
$ uv run python -m pulse.lake bigdata/raw/openmeteo data/lake
wrote 438,360 rows to 50 files (5.7 MB) in 1.2 s
$ find data/lake/city=Kathmandu/year=2025
data/lake/city=Kathmandu/year=2025
data/lake/city=Kathmandu/year=2025/00000000.parquet
```

One hundred JSON files totaling 31 MB became 50 Parquet files totaling 5.7 MB, with types and AQI categories baked in, in under two seconds.

### Querying the lake

Both Polars and DuckDB read the lake with a glob and turn partition folders back into columns:

```python title="bench/query_lake.py"
from pathlib import Path

import duckdb
import polars as pl

from pulse.perf import bench

LAKE = Path("data/lake")
CSV = Path("bigdata/pulse_hourly_2016_2025.csv")

lake = pl.scan_parquet(LAKE / "**/*.parquet", hive_partitioning=True)
query = (
    lake.filter((pl.col("city") == "Kathmandu") & (pl.col("year") == 2024))
    .group_by("aqi_category")
    .agg(hours=pl.len())
    .sort("aqi_category")
)
print(query.collect())

sql = f"""
    SELECT city, year, round(avg(pm2_5), 1) AS pm25,
           count(*) FILTER (WHERE aqi_category = 'Unhealthy') AS unhealthy_h
    FROM read_parquet('{LAKE}/**/*.parquet', hive_partitioning = true)
    WHERE year = 2024
    GROUP BY ALL ORDER BY pm25 DESC
"""
print(duckdb.sql(sql))

one_csv = f"SELECT avg(pm2_5) FROM read_csv('{CSV}') WHERE city = 'Kathmandu'"
one_lake = (f"SELECT avg(pm2_5) FROM read_parquet('{LAKE}/**/*.parquet', "
            "hive_partitioning = true) WHERE city = 'Kathmandu'")
print(bench(lambda: duckdb.sql(one_csv).fetchall(), label="DuckDB over CSV"))
print(bench(lambda: duckdb.sql(one_lake).fetchall(), label="DuckDB over lake"))
```

```output title="Output"
shape: (6, 2)
┌────────────────┬───────┐
│ aqi_category   ┆ hours │
│ ---            ┆ ---   │
│ enum           ┆ u32   │
╞════════════════╪═══════╡
│ null           ┆ 97    │
│ Good           ┆ 1791  │
│ Moderate       ┆ 3785  │
│ USG            ┆ 956   │
│ Unhealthy      ┆ 2037  │
│ Very Unhealthy ┆ 118   │
└────────────────┴───────┘
┌────────────┬───────┬────────┬─────────────┐
│    city    │ year  │  pm25  │ unhealthy_h │
│  varchar   │ int64 │ double │    int64    │
├────────────┼───────┼────────┼─────────────┤
│ Biratnagar │  2024 │   41.8 │        2202 │
│ Bharatpur  │  2024 │   39.0 │        2206 │
│ Kathmandu  │  2024 │   34.2 │        2037 │
│ Dharan     │  2024 │   29.7 │        1634 │
│ Pokhara    │  2024 │   22.7 │         506 │
└────────────┴───────┴────────┴─────────────┘
DuckDB over CSV        best    266.35 ms   median    311.83 ms  (5 runs)
DuckDB over lake       best     13.69 ms   median     16.51 ms  (5 runs)
```

The Polars query touches exactly one of 50 files. The `aqi_category` sort follows the Enum's logical order (Good before Moderate), not the alphabet, and the 97 null rows are 2024's sensor outages, visible instead of silently dropped. DuckDB's `count(*) FILTER (WHERE ...)` is standard SQL for a conditional count, and `GROUP BY ALL` groups by every non-aggregated column.

The benchmark is the payoff. The same question took about 270–330 ms over CSV and 9–18 ms over the lake across three runs: roughly 20× faster, because the engine reads 10 of 50 small, compressed files and only the `pm2_5` column inside them, instead of parsing 24 MB of text. For reference, a single unpartitioned Parquet file of the whole dataset is 4.7 MB and answered in 13–20 ms. Partitioning pays off most when filters are selective and the data is large; on tiny data, its overhead of many files roughly cancels its pruning benefit.

## Choosing the right tool

You now have four engines that can answer the same question. They overlap heavily, and teams waste weeks on rewrites chasing small gains. The table summarizes where each one shines:

| Tool | Best when | Watch out for |
|---|---|---|
| pandas | Data fits comfortably in RAM; rich ecosystem (sklearn, statsmodels, plotting) | Single-threaded; eager copies; slow row-wise code |
| Polars | Larger-than-comfortable data on one machine; long transform chains; pipelines | Different API; strict types; some libraries expect pandas |
| DuckDB | SQL-minded analysis; querying files and lakes in place; joins and windows | SQL strings in Python code; results must convert to frames |
| Spark | Data beyond one machine (hundreds of GB to TB); an existing cluster | Cluster cost and complexity; slow for small data |

A practical decision procedure for Pulse-sized work:

1. Start with pandas and good dtypes. Most "pandas is slow" problems are loops and `apply`, which vectorization fixes in place.
2. When memory gets tight or a pipeline's transform chain grows long, move that pipeline to Polars lazy frames. Convert to pandas at the edges, where modeling and plotting libraries need it.
3. When the question is naturally SQL, or the data lives in Parquet files you do not want to load, use DuckDB. It is also a superb tool for ad-hoc exploration of a lake.
4. Reach for Spark (or a cloud warehouse) only when a single machine with 64–256 GB of RAM genuinely cannot do the job. Modern single-node engines handle far more than most teams assume.

Because all four speak Arrow, these are not exclusive choices. A typical Pulse job might read the lake with DuckDB, transform with Polars, and hand a small result to pandas and scikit-learn in Chapter 16, all without serializing data between them.

## Project checkpoint

:::project Pulse milestone: a fast, columnar foundation
The Pulse repository gains two modules and a data folder:

- `src/pulse/perf.py`: `timer`, `bench`, `peak_memory`, `optimize_dtypes`, `memory_report`.
- `src/pulse/lake.py`: `OpenMeteoRawSource`, transforms `parse_and_type`, `add_aqi_category`, `add_partition_keys`, `PartitionedParquetSink`, `Pipeline`; runnable with `uv run python -m pulse.lake bigdata/raw/openmeteo data/lake`.
- `data/lake/city=*/year=*/`: ten years of typed hourly readings with AQI categories (50 files, 5.7 MB).
- `bench/`: the benchmark scripts from this chapter, so anyone can re-measure on their own machine.

Add `polars` and `duckdb` to the project with `uv add polars duckdb` (pandas and PyArrow are already dependencies). Chapter 17 treats this lake as the *staged* zone of the ETL pipeline, between immutable raw JSON and the Postgres warehouse.
:::

## Common pitfalls and best practices

- **Optimizing without measuring.** Intuition about bottlenecks is unreliable. Time the real workload with `bench`, find the slowest step, change one thing, and measure again on the same machine.
- **Trusting one timing run.** Caches, other processes and CPU frequency scaling all add noise, especially on shared machines. Warm up, repeat, report best and median, and compare ratios rather than absolute numbers.
- **Measuring memory with the wrong tool.** `tracemalloc` misses Arrow, Polars and DuckDB allocations, and `memory_usage()` without `deep=True` undercounts text. Use `memory_usage(deep=True)` for DataFrame size and peak RSS in a fresh process for whole-job memory.
- **Row-wise `apply` and `iterrows` on large frames.** They were 850–5,000× slower than vectorized code here. Express logic on whole columns with arithmetic, `np.where`, `np.select` or `pd.cut`; if you truly need Python per row, iterate over `zip` of plain lists.
- **Defensive `.copy()` and chained assignment.** Under pandas 3's Copy-on-Write, `.copy()` duplicates everything for no benefit, and `df[mask]["col"] = x` never modifies `df`. Assign with a single `.loc[mask, "col"] = x`.
- **Averaging averages across chunks.** Means, medians and distinct counts do not combine. Carry sums and counts per chunk, or let a streaming engine (Polars, DuckDB) do the aggregation.
- **Downcasting identifiers and keys.** `float32` is fine for sensor readings with a few significant digits; it is wrong for IDs, money, or values you join on. Downcast measurements, keep keys exact.
- **Over-partitioning.** Thousands of tiny Parquet files are slower than one medium file. Partition on columns that queries filter by, aiming for files of tens to hundreds of megabytes in production.

## Key takeaways

- Measure first: `perf_counter` and `timeit` for time, `memory_usage(deep=True)` for DataFrame size, peak RSS for whole-process memory; repeat runs and compare ratios.
- Honest dtypes (`float32`, `uint8`, `category`, declared at read time with the PyArrow engine) cut Pulse's ten-year frame from 31.6 MB to 13.2 MB and read it 2.5× faster.
- Vectorized NumPy expressions beat `apply(axis=1)` and `iterrows` by three to four orders of magnitude because the loop runs in compiled code over contiguous buffers.
- Broadcasting aligns shapes from the right and stretches size-1 dimensions without copying; Copy-on-Write makes label-only operations free and chained assignment a no-op.
- Polars' lazy API and DuckDB optimize whole queries (projection and predicate pushdown), stream data larger than memory, and use all cores.
- Arrow is the shared columnar memory format that lets pandas, Polars and DuckDB exchange data without copying.
- A pipeline is ingestion → transformation → storage; keeping the three components small and separate, and writing partitioned Parquet atomically, makes it testable, swappable and fast to query.

## Hands-on exercises

1. **Read-time dtypes for the one-year file.** Apply `optimize_dtypes` to `data/pulse_hourly_2025.csv`, then write a `read_pulse_csv(path)` function in `perf.py` that declares those dtypes in `read_csv` with `engine="pyarrow"`. Use `memory_report` and `bench` to compare it with a default `read_csv`. *Hint:* reuse the `DTYPES` dictionary from `bench/read_options.py`, and assert that both DataFrames hold the same values after casting. *Done when:* your function returns a frame at least 50% smaller than the default, and you can state its read-time speedup from three runs.

2. **Vectorize a heat index.** The US National Weather Service heat index combines temperature and humidity with a polynomial (the Rothfusz regression, in °F). Implement it three ways, as a scalar function used with `apply(axis=1)`, as a `zip` loop, and vectorized with NumPy using `np.where` for the low-temperature branch, and benchmark all three on the ten-year data. *Hint:* convert °C to °F with vectorized arithmetic first, and verify the three versions agree with `pd.testing.assert_series_equal` before timing. *Done when:* all three agree and you have a table of best and median times showing the vectorized speedup.

3. **Extend the lake pipeline.** Add a transform `add_daily_rain(lf)` that adds each row's daily rainfall total per city using a Polars window expression (`.sum().over(...)`), and a second sink, `DuckDBSink(path)`, that loads the transformed frame into a DuckDB database file table `readings`. Run the pipeline with both sinks and compare query times for "monthly rainfall per city in 2024" against the Parquet lake and against the DuckDB table. *Hint:* a sink only needs a `write(frame) -> int` method to satisfy the `Sink` protocol; DuckDB can `CREATE TABLE readings AS SELECT * FROM df` from a Polars DataFrame variable. *Done when:* both sinks produce identical monthly totals and you can explain which storage you would choose for Pulse's dashboard, and why.
