import pandas as pd
import pandera.pandas as pa

from pulse.clean import READINGS_SCHEMA

pd.set_option("display.width", 88)
bad = pd.DataFrame(
    {
        "time": pd.to_datetime(
            ["2025-01-01 00:00", "2025-01-01 00:00", "2025-01-01 01:00"]
        ),
        "city": ["Kathmandu", "Kathmandu", "Lalitpur"],
        "pm2_5": [83.8, 120.4, -4.0],
    }
)
try:
    READINGS_SCHEMA.validate(bad, lazy=True)  # lazy: collect every failure
except pa.errors.SchemaErrors as err:
    cases = err.failure_cases[["column", "check", "failure_case", "index"]]
    cases["check"] = cases["check"].str.slice(0, 26)  # long isin() text
    print(cases.to_string(index=False))
