"""Compare the fine-tunes with a retrieval baseline on the held-out test split."""

import json
from collections import Counter
from pathlib import Path

from peft import PeftModel
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.neighbors import NearestNeighbors
from transformers import AutoModelForCausalLM, AutoTokenizer

from common import load_jsonl
from scoring import HEADER, Predictor, lm_predictor, score

TRAIN, TEST = Path("data/sft/train.jsonl"), Path("data/sft/test.jsonl")


def retrieval_predictor(k: int = 5) -> Predictor:
    """Retrieve the k most similar labeled tickets and take a majority vote."""
    rows = load_jsonl(TRAIN)
    texts = [r["messages"][0]["content"] for r in rows]
    labels = [r["messages"][1]["content"] for r in rows]
    vec = TfidfVectorizer(ngram_range=(1, 2)).fit(texts)
    index = NearestNeighbors(n_neighbors=k, metric="cosine").fit(vec.transform(texts))

    def predict(text: str) -> str:
        _, idx = index.kneighbors(vec.transform([text.lower()]))
        return Counter(labels[i] for i in idx[0]).most_common(1)[0][0]

    return predict


tok = AutoTokenizer.from_pretrained("artifacts/base")


def lora(adapter: str):
    base = AutoModelForCausalLM.from_pretrained("artifacts/base")
    return PeftModel.from_pretrained(base, adapter).merge_and_unload()


systems: dict[str, Predictor] = {
    "retrieval k=5": retrieval_predictor(),
    "base model": lm_predictor(
        AutoModelForCausalLM.from_pretrained("artifacts/base"), tok
    ),
    "LoRA r=8": lm_predictor(lora("artifacts/lora-r8"), tok),
    "LoRA r=8 + head": lm_predictor(lora("artifacts/lora-r8-head"), tok),
    "full fine-tune": lm_predictor(
        AutoModelForCausalLM.from_pretrained("artifacts/full-ft"), tok
    ),
}
print(HEADER)
for name, predict in systems.items():
    print(score(name, predict, TEST).row())

# Where does the weakest fine-tune go wrong? Errors by gold team.
predict = systems["LoRA r=8"]
errors: Counter[str] = Counter()
for ex in load_jsonl(TEST):
    gold = json.loads(ex["messages"][1]["content"])
    if predict(ex["messages"][0]["content"]) != ex["messages"][1]["content"]:
        errors[gold["team"]] += 1
print("LoRA r=8 errors by gold team:", dict(errors))
