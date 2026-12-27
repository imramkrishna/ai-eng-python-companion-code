"""Build a tiny Llama-style model from a config and pretrain it on ticket text."""

import json
import random
from pathlib import Path

import torch
from transformers import AutoTokenizer, LlamaConfig, LlamaForCausalLM

from common import collate, load_jsonl

torch.manual_seed(51)
tok = AutoTokenizer.from_pretrained("artifacts/tokenizer")

config = LlamaConfig(
    vocab_size=len(tok),
    hidden_size=128,
    intermediate_size=256,
    num_hidden_layers=2,
    num_attention_heads=4,
    num_key_value_heads=4,
    max_position_embeddings=128,
    bos_token_id=tok.bos_token_id,
    eos_token_id=tok.eos_token_id,
    pad_token_id=tok.pad_token_id,
)
model = LlamaForCausalLM(config)  # random weights: nothing is downloaded
print(f"parameters: {model.num_parameters():,}")

# "Pretraining": next-token prediction on ticket texts and on unrelated JSON,
# so the base knows both languages but has never seen a ticket paired with a label.
rng = random.Random(51)
texts = [
    ex["messages"][0]["content"] for ex in load_jsonl(Path("data/sft/train.jsonl"))
]
values = ["data", "api", "billing", "security", "high", "low", "ok", "failed"]
for _ in range(len(texts)):
    keys = rng.sample(["team", "priority", "status", "city", "owner"], k=2)
    texts.append(json.dumps({k: rng.choice(values) for k in keys}))
rows = []
for t in texts:
    ids = [tok.bos_token_id, *tok(t)["input_ids"], tok.eos_token_id]
    rows.append({"input_ids": ids, "labels": ids})

opt = torch.optim.AdamW(model.parameters(), lr=3e-3)
model.train()
for step in range(1, 301):
    batch = collate(rng.sample(rows, 32), tok.pad_token_id)
    loss = model(**batch).loss
    loss.backward()
    opt.step()
    opt.zero_grad()
    if step % 100 == 0:
        print(f"step {step:>3}  lm loss {loss.item():.3f}")

model.save_pretrained("artifacts/base")
tok.save_pretrained("artifacts/base")
