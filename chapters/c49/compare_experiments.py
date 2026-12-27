"""Compare the experiments recorded against one dataset."""

import pandas as pd
from phoenix.client import Client

client = Client(base_url="http://localhost:8490")
dataset = client.datasets.get_dataset(dataset="atlas-golden-v1")

rows = []
for exp in client.experiments.list(dataset_id=dataset.id):
    ran = client.experiments.get_experiment(experiment_id=exp["id"])
    scores = pd.DataFrame(
        {"name": r.name, "score": r.result["score"]} for r in ran["evaluation_runs"]
    )
    row = scores.groupby("name")["score"].mean().to_dict()
    runs = pd.DataFrame(ran["task_runs"])
    seconds = (
        pd.to_datetime(runs["end_time"]) - pd.to_datetime(runs["start_time"])
    ).dt.total_seconds()
    rows.append({"experiment": exp["name"], **row, "p50_s": seconds.median()})

print(pd.DataFrame(rows).set_index("experiment").sort_index().round(2).to_string())
