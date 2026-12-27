import matplotlib.pyplot as plt
import numpy as np
from sampling import LOGITS, VOCAB, next_token_probs
fig, (a1, a2) = plt.subplots(1, 2, figsize=(8.2, 3.4), sharey=True)
x = np.arange(len(VOCAB)); w = 0.27
for i, t in enumerate((0.5, 1.0, 1.5)):
    a1.bar(x + (i-1)*w, next_token_probs(LOGITS, temperature=t), w, label=f"T = {t}")
a1.set_xticks(x, VOCAB, rotation=35, ha="right"); a1.set_ylabel("probability")
a1.set_title("Temperature reshapes the distribution"); a1.legend()
p = next_token_probs(LOGITS); kept = next_token_probs(LOGITS, top_p=0.9) > 0
a2.bar(x, p, 0.6, color=np.where(kept, "#2b59c3", "#c9d1dc"))
a2.set_xticks(x, VOCAB, rotation=35, ha="right")
a2.set_title("top_p = 0.9 keeps the head (blue)")
for xi, pi in zip(x, p): a2.text(xi, pi+0.01, f"{pi:.2f}", ha="center", fontsize=8)
for a in (a1, a2):
    a.set_axisbelow(True); a.grid(axis="x", visible=False)
fig.savefig("/home/claude/pybook/figures/c26-sampling.png")
