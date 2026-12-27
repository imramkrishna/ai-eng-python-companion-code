"""Plot validation loss curves for the LoRA and full fine-tuning runs."""

import json
from pathlib import Path

import matplotlib.pyplot as plt

RUNS = {
    "LoRA r=2": "lora-r2",
    "LoRA r=8": "lora-r8",
    "LoRA r=8 + lm_head": "lora-r8-head",
    "Full fine-tune": "full",
}

fig, ax = plt.subplots()
for label, name in RUNS.items():
    h = json.loads(Path(f"artifacts/history-{name}.json").read_text())
    pct = h["trainable"] / 459_392
    (line,) = ax.plot(h["val_step"], h["val"], lw=2, label=f"{label} ({pct:.1%})")
    ax.plot(h["step"], h["train"], lw=0.6, alpha=0.25, color=line.get_color())
ax.set_yscale("log")
ax.set_xlabel("training step (batch of 16 tickets)")
ax.set_ylabel("loss on answer tokens (log scale)")
ax.set_title("Validation loss: LoRA vs full fine-tuning on the tiny model")
ax.legend(title="run (trainable share of base)", loc="lower left")
fig.savefig("/home/claude/pybook/figures/c51-loss-curves.png")
