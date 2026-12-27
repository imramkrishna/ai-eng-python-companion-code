"""Generate, clean, deduplicate and split a synthetic Atlas ticket-triage dataset."""

import hashlib
import json
import random
import re
from collections import Counter
from pathlib import Path

CITIES = ["kathmandu", "pokhara", "biratnagar", "bharatpur", "dharan"]
ISSUES = {
    "data": [
        "pm2.5 readings for {city} are missing since {n} hours",
        "the {city} station shows null temperature values",
        "daily_city_stats has no row for {city} yesterday",
        "the {city} chart is flat after the last pipeline run",
    ],
    "api": [
        "the /v1/ask endpoint returns 500 for {city} queries",
        "rate limit errors after {n} requests per minute",
        "the api times out when I request {city} history",
        "the stream from /v1/ask stops after {n} seconds",
    ],
    "billing": [
        "invoice {n} charged us twice this month",
        "our plan still shows the free tier after payment",
        "please send a vat receipt for invoice {n}",
        "the usage bill for {city} looks {n} percent too high",
    ],
    "security": [
        "an api key was pasted in a public repo",
        "someone logged in from an unknown country",
        "a former intern still has admin access",
        "we got a phishing email that looks like pulse labs",
    ],
}
URGENT = ["this is blocking our launch", "customers are affected now", "urgent please"]
CALM = ["no rush", "when you have time", "just letting you know"]
OPENERS = ["hi team,", "hello,", "hey pulse labs,", ""]


def make_ticket(rng: random.Random) -> dict:
    team = rng.choice(list(ISSUES))
    issue = rng.choice(ISSUES[team])
    high = team == "security" or rng.random() < 0.4
    tail = rng.choice(URGENT if high else CALM)
    text = f"{rng.choice(OPENERS)} {issue} - {tail}".strip()
    text = text.format(city=rng.choice(CITIES), n=rng.randint(2, 48))
    if rng.random() < 0.15:  # real exports contain shouting and stray spaces
        text = text.upper() + "  "
    label = {"team": team, "priority": "high" if high else "low"}
    return {"text": text, "label": label}


def normalize(text: str) -> str:
    """Lowercase and collapse whitespace: the form we deduplicate on."""
    return re.sub(r"\s+", " ", text.lower()).strip()


def skeleton(text: str) -> str:
    """Mask the parts that vary between near-duplicates (cities and numbers)."""
    text = normalize(text)
    text = re.sub("|".join(CITIES), "<city>", text)
    return re.sub(r"\d+", "<n>", text)


def bucket(key: str, salt: str = "c51") -> float:
    """A stable pseudo-random number in [0, 1) derived from a key."""
    digest = hashlib.sha256(f"{salt}:{key}".encode()).hexdigest()
    return int(digest[:8], 16) / 0xFFFFFFFF


def to_chat(example: dict) -> dict:
    return {
        "messages": [
            {"role": "user", "content": example["text"]},
            {"role": "assistant", "content": json.dumps(example["label"])},
        ]
    }


def main(out_dir: Path = Path("data/sft"), n: int = 3000, seed: int = 51) -> None:
    rng = random.Random(seed)
    raw = [make_ticket(rng) for _ in range(n)]

    # 1. Exact duplicates after normalization, and conflicting labels.
    seen: dict[str, dict] = {}
    conflicts = 0
    for ex in raw:
        key = normalize(ex["text"])
        if key in seen and seen[key]["label"] != ex["label"]:
            conflicts += 1
        seen.setdefault(key, {"text": key, "label": ex["label"]})
    unique = list(seen.values())

    # 2. Split by skeleton, so near-duplicates land on the same side.
    splits: dict[str, list[dict]] = {"train": [], "val": [], "test": []}
    for ex in unique:
        u = bucket(skeleton(ex["text"]))
        name = "train" if u < 0.8 else "val" if u < 0.9 else "test"
        splits[name].append(ex)

    out_dir.mkdir(parents=True, exist_ok=True)
    for name, rows in splits.items():
        with (out_dir / f"{name}.jsonl").open("w") as f:
            for ex in rows:
                f.write(json.dumps(to_chat(ex)) + "\n")

    print(f"raw={len(raw)} unique={len(unique)} label_conflicts={conflicts}")
    for name, rows in splits.items():
        teams = Counter(ex["label"]["team"] for ex in rows)
        print(f"{name:<5} {len(rows):>4}  {dict(sorted(teams.items()))}")


if __name__ == "__main__":
    main()
