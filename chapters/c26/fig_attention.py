import matplotlib.pyplot as plt
import numpy as np
from attention import attention, causal_mask
rng = np.random.default_rng(26)
tokens = ["PM2.5", " in", " Kathmandu", " was", " very", " high"]
n, vocab_size, d_model, d_head = len(tokens), 1000, 16, 8
token_ids = np.array([412, 87, 903, 120, 655, 371])
E = rng.normal(size=(vocab_size, d_model)); x = E[token_ids]
w_q, w_k, w_v = (rng.normal(scale=d_model**-0.5, size=(d_model, d_head)) for _ in range(3))
_, w = attention(x@w_q, x@w_k, x@w_v, mask=causal_mask(n))
fig, ax = plt.subplots(figsize=(5.2, 4.2))
masked = np.ma.masked_where(causal_mask(n), w)
cmap = plt.get_cmap("Blues").copy(); cmap.set_bad("#f1f3f6")
im = ax.imshow(masked, cmap=cmap, vmin=0, vmax=1)
labels=[t.strip() for t in tokens]
ax.set_xticks(range(n), labels, rotation=35, ha="right"); ax.set_yticks(range(n), labels)
ax.set_xlabel("key (attended-to token)"); ax.set_ylabel("query (current token)")
ax.grid(False)
for i in range(n):
    for j in range(i+1):
        ax.text(j, i, f"{w[i,j]:.2f}", ha="center", va="center", fontsize=8,
                color="white" if w[i,j] > 0.55 else "#1f2933")
ax.set_title("Causal attention weights (one head)")
fig.colorbar(im, ax=ax, shrink=0.8, label="weight")
fig.savefig("/home/claude/pybook/figures/c26-attention-heatmap.png")
