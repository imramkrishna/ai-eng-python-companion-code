"""Read the spans back from Phoenix as a DataFrame."""

import pandas as pd
from phoenix.client import Client

pd.set_option("display.width", 88)
pd.set_option("display.max_columns", 8)

client = Client(base_url="http://localhost:8490")
spans = client.spans.get_spans_dataframe(project_identifier="atlas-dev")
print(spans.shape)
spans["ms"] = (spans["end_time"] - spans["start_time"]).dt.total_seconds() * 1000
cols = ["name", "span_kind", "ms", "attributes.llm.token_count.prompt"]
print(spans[cols].round(0).head(7).to_string(index=False))
