"""Measure how much a naive random split leaks into the validation set."""

import random

from make_data import make_ticket, normalize, skeleton

rng = random.Random(51)
raw = [make_ticket(rng) for _ in range(3000)]
rng.shuffle(raw)
train, val = raw[:2400], raw[2400:]

train_exact = {normalize(ex["text"]) for ex in train}
train_skel = {skeleton(ex["text"]) for ex in train}
exact = sum(normalize(ex["text"]) in train_exact for ex in val) / len(val)
near = sum(skeleton(ex["text"]) in train_skel for ex in val) / len(val)
print(f"naive split: {exact:.0%} of val is an exact duplicate of a train row")
print(f"naive split: {near:.0%} of val shares a skeleton with a train row")
