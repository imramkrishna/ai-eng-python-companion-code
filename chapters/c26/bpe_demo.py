from pathlib import Path

from bpe import BPETokenizer

corpus = "\n".join(p.read_text() for p in sorted(Path("data/docs").glob("*.md")))
tok = BPETokenizer()
tok.train(corpus, vocab_size=512)

ids = tok.encode("Rerun the pipeline for Pokhara.")
print(ids)
print([tok.decode([i]) for i in ids])

for text in [
    "Rerun the pipeline for Pokhara.",
    "PM2.5 in Kathmandu was 182 µg/m³.",
    "काठमाडौंको हावा",  # "Kathmandu's air" in Nepali
]:
    n_bytes = len(text.encode("utf-8"))
    n_tokens = len(tok.encode(text))
    print(f"{len(text):>2} chars, {n_bytes:>2} bytes -> {n_tokens:>2} tokens")

assert tok.decode(tok.encode(corpus)) == corpus  # lossless round trip
