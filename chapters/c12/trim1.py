from pathlib import Path
p = Path("/home/claude/pybook/src/c12-1-performance.md"); t = p.read_text()
def r(a, b=""):
    global t
    assert a in t, a[:60]
    t = t.replace(a, b, 1)

r("Optimization without measurement is guesswork, and guesses about performance are wrong surprisingly often. The plan for every section in this chapter is the same: write the obvious version, measure it, change one thing, and measure again. To make that cheap, the first piece of code is a tiny measuring kit.",
  "Optimization without measurement is guesswork, and guesses about performance are often wrong. Every section in this chapter follows one loop: write the obvious version, measure it, change one thing, measure again.")
r("All examples use the ten-year Pulse dataset. Like the one-year file, it is synthetic but shaped exactly like Open-Meteo responses; generate it once from the project root (Chapter 7 introduced the script):",
  "All examples use the ten-year Pulse dataset, synthetic but shaped exactly like Open-Meteo responses. Generate it once (Chapter 7 introduced the script):")
r("This writes `bigdata/pulse_hourly_2016_2025.csv` (24.2 MB) and 100 raw JSON files under `bigdata/raw/openmeteo/`, one weather file and one air-quality file per city per year.",
  "This writes `bigdata/pulse_hourly_2016_2025.csv` (24.2 MB) and 100 raw JSON files, a weather and an air-quality file per city per year.")
r("Python ships three clocks you will see in the wild. `time.time()` is wall-clock time that can jump when the system clock is adjusted; `time.process_time()` counts only CPU time of your process; `time.perf_counter()` is a monotonic, high-resolution clock meant for exactly this job. The module below wraps it, plus `timeit` and `tracemalloc`, into three helpers you will use for the rest of the chapter.",
  "`time.time()` can jump when the system clock is adjusted, and `time.process_time()` counts only CPU time; `time.perf_counter()` is the monotonic, high-resolution clock meant for timing code. The module below wraps it, `timeit` and `tracemalloc` into three helpers.")
r('''"""Measure before you optimize: timing, memory and dtype helpers for Pulse."""

from __future__ import annotations
''', '''"""Measure before you optimize: timing, memory and dtype helpers for Pulse."""
''')
r('''A few decisions here matter more than they look:

- `timer` is a context manager (Chapter 3), so the `finally` clause prints even if the block raises. Use it for one-off, coarse timings.
- `bench` uses `timeit.Timer`, which accepts a zero-argument callable as well as a statement string. It performs one untimed warm-up call, then repeats the measurement. It reports the **best** run, which approximates the cost with the least interference, and the **median**, which is what a user typically sees. Never trust a single run.
- `peak_memory` starts `tracemalloc`, runs the function and reads the peak traced allocation. `gc.collect()` first clears garbage from earlier work so it does not pollute the number.''',
'''`timer` is a context manager (Chapter 3) for coarse one-off timings; its `finally` prints even if the block raises. `bench` hands a zero-argument callable to `timeit.Timer`, makes one untimed warm-up call, then reports the **best** run (the cost with least interference) and the **median** (what users typically see). Never trust a single run. `peak_memory` collects garbage first so earlier work does not pollute the traced peak.''')
r("`time.perf_counter()` is `performance.now()` in seconds instead of milliseconds. `bench` is a miniature version of what `tinybench` or `vitest bench` does for you: warm up, repeat, report statistics. `tracemalloc` has no direct Node equivalent; the closest is `process.memoryUsage().heapUsed` sampled around a call, which is far coarser.",
  "`time.perf_counter()` is `performance.now()` in seconds. `bench` is a miniature `tinybench` or `vitest bench`: warm up, repeat, report statistics. The nearest Node analogue of `tracemalloc` is sampling `process.memoryUsage().heapUsed` around a call, which is far coarser.")
r('''print(f"memory_usage(deep=True):          {df.memory_usage(deep=True).sum() / 1e6:.1f} MB")''',
  '''print(f"memory_usage(deep=True):          {df.memory_usage(deep=True).sum() / 1e6:.1f}")''')
r('''memory_usage(deep=True):          31.6 MB''', '''memory_usage(deep=True):          31.6''')
r("All timings in this chapter were measured on a shared two-core cloud machine, re-run two or three times, and the numbers shown are representative runs. Yours will differ; the *ratios* between approaches are what transfer.",
  "All timings in this chapter come from a shared two-core cloud machine, re-run two or three times; the numbers shown are representative. Yours will differ. The *ratios* between approaches are what transfer.")
r("Two memory numbers disagree, and the disagreement is instructive. `memory_usage(deep=True)` says the finished DataFrame holds 31.6 MB. `tracemalloc` reports a 46.5 MB *peak* while reading, because the parser holds intermediate buffers that are released afterward. Peak memory, not final size, is what crashes a job.",
  "The finished DataFrame holds 31.6 MB, but reading it peaked at 46.5 MB of traced allocations because the parser holds temporary buffers. Peak memory, not final size, is what crashes a job.")
r("`tracemalloc` hooks Python's memory allocator. NumPy reports its array buffers to it, so numeric columns show up. Apache Arrow, however, allocates from its own memory pool. In pandas 3 the default string dtype is stored in Arrow, so the 7.1 MB of city names in this DataFrame are invisible to `tracemalloc` and visible only through `pa.total_allocated_bytes()`. Polars and DuckDB also allocate outside Python. For an honest total across libraries, measure the process's peak resident set size (RSS), as the streaming section does.",
  "`tracemalloc` hooks Python's allocator. NumPy reports its buffers to it, but Apache Arrow allocates from its own pool. pandas 3 stores strings in Arrow, so the 7.1 MB of city names are invisible to `tracemalloc` and visible only through `pa.total_allocated_bytes()`. Polars and DuckDB also allocate outside Python. For an honest total, measure the process's peak resident set size (RSS), as the streaming section does.")
p.write_text(t)
