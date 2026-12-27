from pathlib import Path
import re
p = Path("/home/claude/pybook/src/c12-1-performance.md"); t = p.read_text()
def r(a, b=""):
    global t
    assert a in t, a[:70]
    t = t.replace(a, b, 1)
def cut_between(start, end, new):
    global t
    i = t.index(start); j = t.index(end, i) + len(end)
    t = t[:i] + new + t[j:]

# --- dtypes: drop pycon listing, replace with prose
cut_between("### Reading the default memory profile", "Three facts stand out.",
"""### Reading the default memory profile

`df.dtypes` shows the defaults: `datetime64[us]` for `time`, `str` for `city`, `int64` for humidity and `float64` for everything else. `df.memory_usage(deep=True)` attributes 7.1 MB to `city` and 3.51 MB to every other column: 8 bytes × 438,360 rows. Three facts stand out.""")
r("The function below picks the smallest safe dtype per column: floats are downcast to `float32`, integers to the smallest signed or unsigned type that holds their range, and low-cardinality strings become categoricals. Add it to `perf.py`.",
  "The function below picks the smallest safe dtype per column: `float32` for floats, the smallest integer type that holds the range, and categoricals for low-cardinality strings.")
cut_between('''

def memory_report(before: pd.DataFrame, after: pd.DataFrame) -> pd.DataFrame:''', '''    return report.round(2)
```''', "\n```")
r("`pd.to_numeric(..., downcast=...)` checks the actual values before choosing a type, so it never overflows: humidity fits `uint8` (0–255), so it gets `uint8`. The cardinality ratio guards the categorical conversion. A category stores each distinct value once plus a small integer code per row, which is a win only when values repeat a lot; a free-text `notes` column would get *bigger*. Run it:",
  "`pd.to_numeric(..., downcast=...)` inspects the actual values, so it never overflows: humidity (12–100) gets `uint8`. A category stores each distinct value once plus a small integer code per row, a win only when values repeat; the cardinality ratio keeps free text out. A companion `memory_report(before, after)` in `perf.py` (see the companion code) tabulates dtypes and megabytes per column:")
r("A 58% reduction, with no information lost: `float32` keeps about seven significant digits, and every reading has at most four. Scale the same proportions to a national network of 500 stations and you are choosing between 3.2 GB and 1.3 GB, which is the difference between \"fits on the laptop\" and \"does not.\"",
  "A 58% reduction with no information lost: `float32` keeps about seven significant digits and every reading has at most four. At 500 stations the same ratio separates 3.2 GB from 1.3 GB, \"fits on the laptop\" from \"does not.\"")
r("Optimizing after loading still pays the peak cost of the wide version. Declaring dtypes in `read_csv` avoids ever building it, and switching to the multithreaded PyArrow CSV parser usually speeds parsing up too:",
  "Optimizing after loading still pays the peak cost of the wide version. Declaring dtypes in `read_csv` avoids building it, and the multithreaded PyArrow parser is faster:")
r('''DTYPES = {
    "city": "category",
    "temperature_2m": "float32",
    "relative_humidity_2m": "uint8",
    "precipitation": "float32",
    "wind_speed_10m": "float32",
    "pm2_5": "float32",
    "pm10": "float32",
}''', '''FLOATS = ["temperature_2m", "precipitation", "wind_speed_10m", "pm2_5", "pm10"]
DTYPES = {"city": "category", "relative_humidity_2m": "uint8"} | dict.fromkeys(
    FLOATS, "float32"
)''')
r("The `lambda kw=kwargs:` default argument freezes the current dictionary into each lambda; without it, every lambda would see the last loop value (the classic late-binding closure trap from Chapter 3). The PyArrow engine with explicit dtypes is both 2.5× faster than the default parser and 58% smaller.",
  "The `kw=kwargs` default argument freezes each dictionary into its lambda, avoiding Chapter 3's late-binding closure trap. The PyArrow engine with explicit dtypes is 2.5× faster and 58% smaller than the default.")
r("The last row, `dtype_backend=\"pyarrow\"`, stores every column as an Arrow array (`double[pyarrow]`, `string[pyarrow]`, `timestamp[s][pyarrow]`). It is the fastest read because no conversion to NumPy happens, but it keeps 64-bit types, so memory barely moves. Its real strengths are elsewhere: true missing values in every type and zero-copy hand-off to other Arrow tools, which the Arrow section shows.",
  "`dtype_backend=\"pyarrow\"` stores every column as an Arrow array (`double[pyarrow]`, `string[pyarrow]`). It reads fastest because nothing converts to NumPy, but it keeps 64-bit types. Its strengths are true missing values in every type and zero-copy hand-off to other Arrow tools.")
r("NumPy has no missing-value marker for integers, which is why a single gap silently turns an integer column into `float64`. pandas offers two fixes. Nullable dtypes such as `Int16` and `Float32` (capitalized) add a separate boolean mask; Arrow dtypes such as `int16[pyarrow]` add a validity bitmap with one *bit* per value. Here is the cost of the `pm2_5` column, which has 8,137 missing hours, in each representation:",
  "NumPy has no missing-value marker for integers, so one gap silently turns an integer column into `float64`. Nullable dtypes such as `Int16` and `Float32` (capitalized) add a boolean mask; Arrow dtypes such as `int16[pyarrow]` add a validity bitmap with one *bit* per value. The `pm2_5` column (8,137 missing hours) costs:")
r("For floats, NaN is a perfectly good missing marker and `float32` wins. For integer counts with gaps, booleans with an \"unknown\" state, or text, reach for the nullable or Arrow types instead of letting pandas promote to `float64` or `object`.",
  "For floats, NaN is a fine marker and `float32` wins. For integers with gaps, nullable booleans or text, use nullable or Arrow types rather than letting pandas promote to `float64` or `object`.")
r("`float32` stores 73.8 as the nearest representable value, 73.80000305175781. Inside pandas you rarely notice, because NumPy compares a `float32` column to the Python float `73.8` in 32-bit precision. But `float(df[\"pm2_5\"].iloc[0])`, a join against a `float64` column, or a JSON export shows the long tail. Keep keys and money out of floats entirely, round on output, and downcast measurements, not identifiers.",
  "`float32` stores 73.8 as 73.80000305175781. NumPy compares a `float32` column with the Python float `73.8` in 32-bit precision, so filters still work, but `float(df[\"pm2_5\"].iloc[0])`, a join with a `float64` column or a JSON export shows the tail. Downcast measurements, never keys or money.")
p.write_text(t)
