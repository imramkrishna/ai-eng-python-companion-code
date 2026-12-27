"""CPU latency of cross-encoder reranking vs number of candidates (random weights)."""

import time

import torch
from transformers import BertConfig, BertForSequenceClassification

torch.manual_seed(46)
torch.set_num_threads(2)
# Same shape as cross-encoder/ms-marco-MiniLM-L6-v2: latency depends on shape only.
MINILM_L6 = BertConfig(
    vocab_size=30522,
    hidden_size=384,
    num_hidden_layers=6,
    num_attention_heads=12,
    intermediate_size=1536,
    num_labels=1,
)
TINY = BertConfig(
    vocab_size=4000,
    hidden_size=96,
    num_hidden_layers=2,
    num_attention_heads=4,
    intermediate_size=384,
    num_labels=1,
)


def time_rerank(config: BertConfig, n: int, seq_len: int = 256, reps: int = 7) -> float:
    """Best-of-reps milliseconds to score n (query, passage) pairs of seq_len tokens."""
    model = BertForSequenceClassification(config).eval()
    ids = torch.randint(1000, config.vocab_size, (n, seq_len))
    mask = torch.ones_like(ids)
    times = []
    with torch.inference_mode():
        model(input_ids=ids[:2], attention_mask=mask[:2])  # warm-up
        for _ in range(reps):
            start = time.perf_counter()
            for b in range(0, n, 32):  # batch_size=32, as CrossEncoder.predict
                model(input_ids=ids[b : b + 32], attention_mask=mask[b : b + 32])
            times.append((time.perf_counter() - start) * 1000)
    return min(times)  # the least-disturbed run on a shared machine


print(f"{'candidates':>10}{'MiniLM-L6 ms':>14}{'tiny ms':>9}")
for n in (5, 10, 20, 40, 80):
    print(f"{n:>10}{time_rerank(MINILM_L6, n):>14.0f}{time_rerank(TINY, n):>9.0f}")
