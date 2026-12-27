"""Train a tiny cross-encoder from scratch on CPU and save it for CrossEncoder()."""

import random
import re
import time
from pathlib import Path

import torch
import torch.nn.functional as F
from tokenizers.implementations import BertWordPieceTokenizer
from transformers import BertConfig, BertForSequenceClassification, BertTokenizerFast

from services.atlas_ai.evals.retrieval_bench import load_cases, load_corpus
from services.atlas_ai.rag.bm25 import BM25Index, analyze
from services.atlas_ai.rag.chunking import markdown_chunks

OUT = Path("models/atlas-tiny-reranker")
SEED, GROUP, EPOCHS, MAX_LEN = 46, 4, 5, 160  # GROUP: 1 positive, 3 negatives
SAMPLES = 3  # pseudo-queries drawn per sentence
random.seed(SEED)
torch.manual_seed(SEED)
torch.set_num_threads(2)

passages = load_corpus(Path("data/docs"), markdown_chunks)
texts = [p.content for p in passages]
bm25 = BM25Index(texts)
held_out = {c.question for c in load_cases(Path("data/eval/atlas_golden.jsonl"))}


def pseudo_queries(text: str) -> list[str]:
    """Inverse-cloze style: a sentence's content words stand in for a question."""
    # Skip the breadcrumb; stay inside the ~160 tokens the model will actually read.
    body = text.split("\n\n", 1)[-1][:600]
    out = []
    for sentence in re.split(r"(?<=[.!?|])\s+|\n", body):
        words = analyze(sentence)
        for _ in range(SAMPLES if len(words) >= 4 else 0):
            keep = sorted(random.sample(range(len(words)), k=min(len(words), 5)))
            out.append(" ".join(words[i] for i in keep))
    return out


# 1. Training groups: (query, [positive, 1 hard negative, 2 random negatives]).
groups: list[tuple[str, list[str]]] = []
for pid, text in enumerate(texts):
    for query in pseudo_queries(text):
        assert query not in held_out  # golden questions never enter training
        wrong = [i for i, _ in bm25.search(query, 5) if i != pid]  # BM25's mistakes
        hard = wrong[0] if wrong else (pid + 1) % len(texts)
        others = [i for i in range(len(texts)) if i not in (pid, hard)]
        negatives = [hard, *random.sample(others, k=GROUP - 2)]
        groups.append((query, [text] + [texts[j] for j in negatives]))
print(f"{len(groups)} training groups from {len(texts)} passages")

# 2. A WordPiece vocabulary learned from the corpus itself (no downloads).
OUT.mkdir(parents=True, exist_ok=True)
wordpiece = BertWordPieceTokenizer(lowercase=True)
wordpiece.train_from_iterator(
    texts, vocab_size=4000, min_frequency=1, show_progress=False
)
wordpiece.save_model(str(OUT))
tokenizer = BertTokenizerFast(vocab_file=str(OUT / "vocab.txt"), do_lower_case=True)

# 3. A randomly initialized BERT with one output: the relevance logit.
config = BertConfig(
    vocab_size=tokenizer.vocab_size,
    hidden_size=96,
    num_hidden_layers=2,
    num_attention_heads=4,
    intermediate_size=384,
    max_position_embeddings=MAX_LEN,
    num_labels=1,
)
model = BertForSequenceClassification(config)
print(f"parameters: {sum(p.numel() for p in model.parameters()):,}")

# 4. Listwise loss: softmax over each group, the positive (index 0) should win.
optimizer = torch.optim.AdamW(model.parameters(), lr=1e-3, weight_decay=0.01)
start = time.perf_counter()
for epoch in range(1, EPOCHS + 1):
    random.shuffle(groups)
    model.train()
    total = 0.0
    for b in range(0, len(groups), 16):
        batch = groups[b : b + 16]
        queries = [q for q, docs in batch for _ in docs]
        docs = [d for _, ds in batch for d in ds]
        enc = tokenizer(
            queries,
            docs,
            truncation="only_second",
            max_length=MAX_LEN,
            padding=True,
            return_tensors="pt",
        )
        logits = model(**enc).logits.view(len(batch), GROUP)
        loss = F.cross_entropy(logits, torch.zeros(len(batch), dtype=torch.long))
        optimizer.zero_grad()
        loss.backward()
        optimizer.step()
        total += loss.item() * len(batch)
    print(
        f"epoch {epoch}  loss {total / len(groups):.3f}  "
        f"({time.perf_counter() - start:.0f}s)",
        flush=True,
    )

model.save_pretrained(OUT)
tokenizer.save_pretrained(OUT)
print(f"saved to {OUT}")
