"""Measure time to first token (TTFT) and streaming speed against Ollama."""

import json
import time

import httpx


def stream_timing(client: httpx.Client, model: str, prompt: str) -> dict[str, float]:
    payload = {"model": model, "messages": [{"role": "user", "content": prompt}]}
    start = time.perf_counter()
    first: float | None = None
    chunks = 0
    # Ollama streams by default: one JSON object per line (NDJSON).
    with client.stream("POST", "/api/chat", json=payload, timeout=120.0) as resp:
        resp.raise_for_status()
        for line in resp.iter_lines():
            if not line:
                continue
            event = json.loads(line)
            if event.get("message", {}).get("content"):
                chunks += 1
                if first is None:
                    first = time.perf_counter()
            if event.get("done"):
                break
    end = time.perf_counter()
    ttft = (first or end) - start
    return {
        "ttft_s": ttft,
        "total_s": end - start,
        "chunks_per_s": chunks / (end - (first or end)) if chunks > 1 else 0.0,
    }


if __name__ == "__main__":
    with httpx.Client(base_url="http://localhost:11434") as client:
        stats = stream_timing(client, "llama3.2:3b", "List three causes of smog.")
    print({k: round(v, 2) for k, v in stats.items()})
