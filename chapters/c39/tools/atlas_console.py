"""Atlas ops console, an internal tool: streamlit run atlas_console.py"""

import json
import os
from collections.abc import Iterator

import httpx
import pandas as pd
import sqlalchemy as sa
import streamlit as st

DB_URL = os.environ.get(
    "ATLAS_CONSOLE_DB", "postgresql+psycopg://postgres:postgres@localhost:5432/c39"
)
AI_URL = os.environ.get("ATLAS_AI_URL", "http://localhost:8391")
AI_TOKEN = os.environ.get("ATLAS_AI_SERVICE_TOKEN", "dev-service-token")


@st.cache_resource
def engine() -> sa.Engine:
    return sa.create_engine(DB_URL)


@st.cache_data(ttl=30)  # re-query at most every 30 s
def status_counts() -> pd.DataFrame:
    sql = "SELECT status, count(*) AS documents FROM documents_document GROUP BY 1"
    return pd.read_sql(sql, engine()).sort_values("status")


def answer_tokens(question: str, owner_id: int) -> Iterator[str]:
    payload = {"question": question, "owner_id": owner_id}
    headers = {"X-Service-Token": AI_TOKEN}
    with httpx.stream(
        "POST", f"{AI_URL}/v1/ask", json=payload, headers=headers, timeout=60
    ) as r:
        r.raise_for_status()
        for line in r.iter_lines():
            if line.startswith("data:") and '"text"' in line:
                data = json.loads(line[5:])
                if "citations" not in data:  # token events only
                    yield data["text"]


st.title("Atlas ops console")
st.subheader("Documents by status")
counts = status_counts()
st.dataframe(counts, hide_index=True)
st.metric("Failed", int(counts.loc[counts.status == "failed", "documents"].sum()))

st.subheader("Try a question as a user")
owner_id = st.number_input("Owner id", min_value=1, value=1, step=1)
question = st.text_input("Question", key="question")
if st.button("Ask") and question:
    st.write_stream(answer_tokens(question, int(owner_id)))
