"""Load a saved adapter, check it, merge it into the base, and save a plain model."""

import time
from pathlib import Path

import torch
from peft import PeftModel
from transformers import AutoModelForCausalLM, AutoTokenizer


def size_kb(path: Path) -> int:
    return sum(f.stat().st_size for f in path.iterdir()) // 1024


def time_forward(model, batch: dict, n: int = 50) -> float:
    with torch.no_grad():
        start = time.perf_counter()
        for _ in range(n):
            model(**batch)
    return (time.perf_counter() - start) * 1000 / n


tok = AutoTokenizer.from_pretrained("artifacts/base")
adapter_dir = Path("artifacts/lora-r8-head")
print(sorted(p.name for p in adapter_dir.iterdir()))
print(
    f"adapter: {size_kb(adapter_dir)} KB   base: {size_kb(Path('artifacts/base'))} KB"
)

base = AutoModelForCausalLM.from_pretrained("artifacts/base")
model = PeftModel.from_pretrained(base, adapter_dir).eval()
batch = tok.apply_chat_template(
    [{"role": "user", "content": "urgent please - invoice 7 charged us twice"}],
    add_generation_prompt=True,
    return_tensors="pt",
    return_dict=True,
)
with torch.no_grad():
    before = model(**batch).logits
    with model.disable_adapter():  # temporarily the plain base model again
        plain = model(**batch).logits
print(f"adapter changes logits by up to {(before - plain).abs().max():.2f}")
ms_adapter = time_forward(model, batch)

merged = model.merge_and_unload()  # W <- W + (alpha / r) * B @ A, adapters gone
with torch.no_grad():
    after = merged(**batch).logits
print(f"type after merge: {type(merged).__name__}")
print(f"max |logit difference| after merge: {(before - after).abs().max():.2e}")
ms_merged = time_forward(merged, batch)
print(f"forward pass: {ms_adapter:.2f} ms with adapter, {ms_merged:.2f} ms merged")

merged.save_pretrained("artifacts/triage-merged")
tok.save_pretrained("artifacts/triage-merged")
