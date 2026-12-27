"""Fine-tune the tiny base model with a LoRA adapter (PEFT) in a plain PyTorch loop."""

import json
import random
import sys
import time
from pathlib import Path

import torch
from peft import LoraConfig, get_peft_model
from transformers import (
    AutoModelForCausalLM,
    AutoTokenizer,
    get_linear_schedule_with_warmup,
)

from common import collate, encode_sft, load_jsonl

DATA = Path("data/sft")


@torch.no_grad()
def val_loss(model, rows: list[dict], pad_id: int) -> float:
    model.eval()
    losses = [
        model(**collate(rows[i : i + 64], pad_id)).loss.item()
        for i in range(0, len(rows), 64)
    ]
    model.train()
    return sum(losses) / len(losses)


def train(model, tok, steps: int = 300, lr: float = 5e-3, seed: int = 51) -> dict:
    rng = random.Random(seed)
    train_rows = [encode_sft(tok, ex) for ex in load_jsonl(DATA / "train.jsonl")]
    val_rows = [encode_sft(tok, ex) for ex in load_jsonl(DATA / "val.jsonl")]
    trainable = [p for p in model.parameters() if p.requires_grad]
    opt = torch.optim.AdamW(trainable, lr=lr)
    sched = get_linear_schedule_with_warmup(
        opt, num_warmup_steps=20, num_training_steps=steps
    )
    history = {"step": [], "train": [], "val_step": [], "val": []}
    model.train()
    start = time.perf_counter()
    for step in range(1, steps + 1):
        batch = collate(rng.sample(train_rows, 16), tok.pad_token_id)
        loss = model(**batch).loss
        loss.backward()
        opt.step()
        sched.step()
        opt.zero_grad()
        history["step"].append(step)
        history["train"].append(loss.item())
        if step % 25 == 0 or step == 1:
            v = val_loss(model, val_rows, tok.pad_token_id)
            history["val_step"].append(step)
            history["val"].append(v)
            if step % 100 == 0:
                print(f"step {step:>3}  train {loss.item():.3f}  val {v:.3f}")
    history["seconds"] = time.perf_counter() - start
    return history


def lora_model(r: int, train_head: bool = False, base: str = "artifacts/base"):
    model = AutoModelForCausalLM.from_pretrained(base)
    config = LoraConfig(
        r=r,
        lora_alpha=2 * r,  # scale alpha / r = 2
        lora_dropout=0.05,
        target_modules="all-linear",  # every Linear except the output head
        modules_to_save=["lm_head"] if train_head else None,  # fully trained copy
        task_type="CAUSAL_LM",
    )
    return get_peft_model(model, config)


if __name__ == "__main__":
    r = int(sys.argv[1]) if len(sys.argv) > 1 else 8
    train_head = "--head" in sys.argv
    name = f"lora-r{r}" + ("-head" if train_head else "")
    torch.manual_seed(51)
    tok = AutoTokenizer.from_pretrained("artifacts/base")
    model = lora_model(r, train_head)
    model.print_trainable_parameters()
    history = train(model, tok)
    history["trainable"] = sum(p.numel() for p in model.parameters() if p.requires_grad)
    print(f"trained in {history['seconds']:.0f}s")
    model.save_pretrained(f"artifacts/{name}")
    Path(f"artifacts/history-{name}.json").write_text(json.dumps(history))
