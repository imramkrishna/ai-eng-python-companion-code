"""Score a ticket classifier: JSON validity, team and priority accuracy, latency."""

import json
import time
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

import torch

from common import load_jsonl

Predictor = Callable[[str], str]  # ticket text -> raw model output


@dataclass
class Score:
    name: str
    valid_json: float
    team_acc: float
    priority_acc: float
    exact: float
    ms_per_ticket: float

    def row(self) -> str:
        return (
            f"{self.name:<18} {self.valid_json:>6.1%} {self.team_acc:>6.1%} "
            f"{self.priority_acc:>6.1%} {self.exact:>6.1%} {self.ms_per_ticket:>7.1f}"
        )


HEADER = f"{'system':<18} {'json':>6} {'team':>6} {'prio':>6} {'exact':>6} {'ms':>7}"


def parse(raw: str) -> dict | None:
    try:
        out = json.loads(raw)
    except json.JSONDecodeError:
        return None
    return out if isinstance(out, dict) else None


def score(name: str, predict: Predictor, path: Path) -> Score:
    rows = load_jsonl(path)
    valid = team = prio = exact = 0
    start = time.perf_counter()
    for ex in rows:
        gold = json.loads(ex["messages"][1]["content"])
        pred = parse(predict(ex["messages"][0]["content"]))
        if pred is None:
            continue
        valid += 1
        team += pred.get("team") == gold["team"]
        prio += pred.get("priority") == gold["priority"]
        exact += pred == gold
    ms = (time.perf_counter() - start) * 1000 / len(rows)
    n = len(rows)
    return Score(name, valid / n, team / n, prio / n, exact / n, ms)


def lm_predictor(model, tok, max_new_tokens: int = 20) -> Predictor:
    """Greedy-decode the assistant turn for one ticket."""
    model.eval()

    @torch.no_grad()
    def predict(text: str) -> str:
        enc = tok.apply_chat_template(
            [{"role": "user", "content": text}],
            add_generation_prompt=True,
            return_tensors="pt",
            return_dict=True,
        )
        out = model.generate(
            **enc,
            max_new_tokens=max_new_tokens,
            do_sample=False,
            eos_token_id=tok.eos_token_id,
            pad_token_id=tok.pad_token_id,
        )
        new = out[0, enc["input_ids"].shape[1] :]
        return tok.decode(new, skip_special_tokens=True)

    return predict
