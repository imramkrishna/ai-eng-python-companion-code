"""A tiny byte-level BPE tokenizer, trained from scratch."""

import re
from collections import Counter
from itertools import pairwise
from pathlib import Path

# Split text into word-like chunks first; merges never cross chunk boundaries.
PRETOKENIZE = re.compile(r" ?\w+| ?[^\w\s]+|\s+")

Pair = tuple[int, int]


def pair_counts(words: Counter[tuple[int, ...]]) -> Counter[Pair]:
    counts: Counter[Pair] = Counter()
    for word, freq in words.items():
        for pair in pairwise(word):
            counts[pair] += freq
    return counts


def merge_word(word: tuple[int, ...], pair: Pair, new_id: int) -> tuple[int, ...]:
    out: list[int] = []
    i = 0
    while i < len(word):
        if i + 1 < len(word) and (word[i], word[i + 1]) == pair:
            out.append(new_id)
            i += 2
        else:
            out.append(word[i])
            i += 1
    return tuple(out)


class BPETokenizer:
    def __init__(self) -> None:
        self.merges: dict[Pair, int] = {}  # (left, right) -> new token id
        self.vocab: dict[int, bytes] = {i: bytes([i]) for i in range(256)}

    def train(self, text: str, vocab_size: int) -> None:
        chunks = Counter(PRETOKENIZE.findall(text))
        words = Counter({tuple(c.encode("utf-8")): n for c, n in chunks.items()})
        for new_id in range(256, vocab_size):
            counts = pair_counts(words)
            if not counts:
                break
            best = max(counts, key=counts.__getitem__)  # most frequent pair
            self.merges[best] = new_id
            self.vocab[new_id] = self.vocab[best[0]] + self.vocab[best[1]]
            words = Counter({merge_word(w, best, new_id): n for w, n in words.items()})

    def encode(self, text: str) -> list[int]:
        ids: list[int] = []
        for chunk in PRETOKENIZE.findall(text):
            word = tuple(chunk.encode("utf-8"))
            while len(word) > 1:
                # Apply the earliest-learned merge available, as training did.
                pairs = set(pairwise(word))
                pair = min(pairs, key=lambda p: self.merges.get(p, 1 << 30))
                if pair not in self.merges:
                    break
                word = merge_word(word, pair, self.merges[pair])
            ids.extend(word)
        return ids

    def decode(self, ids: list[int]) -> str:
        data = b"".join(self.vocab[i] for i in ids)
        return data.decode("utf-8", errors="replace")


if __name__ == "__main__":
    corpus = "\n".join(p.read_text() for p in sorted(Path("data/docs").glob("*.md")))
    tok = BPETokenizer()
    tok.train(corpus, vocab_size=512)
    print(f"corpus: {len(corpus):,} chars, vocab: {len(tok.vocab)} tokens")
    for (left, right), new_id in list(tok.merges.items())[:6]:
        print(f"{new_id}: {tok.vocab[left]!r} + {tok.vocab[right]!r}")
    print("late merges:", [tok.decode([i]) for i in range(506, 512)])
