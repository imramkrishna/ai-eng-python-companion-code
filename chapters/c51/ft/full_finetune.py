"""Full fine-tune baseline: same data, same step budget, every weight trainable."""

import json
from pathlib import Path

import torch
from transformers import AutoModelForCausalLM, AutoTokenizer

from train_lora import train

torch.manual_seed(51)
tok = AutoTokenizer.from_pretrained("artifacts/base")
model = AutoModelForCausalLM.from_pretrained("artifacts/base")
history = train(model, tok, lr=1e-3)  # full fine-tunes want a smaller step
history["trainable"] = model.num_parameters()
print(f"full: trainable={history['trainable']:,} time={history['seconds']:.0f}s")
model.save_pretrained("artifacts/full-ft")
Path("artifacts/history-full.json").write_text(json.dumps(history))
