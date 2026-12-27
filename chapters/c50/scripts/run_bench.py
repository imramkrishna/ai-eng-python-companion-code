"""Benchmark five models across four APIs against the local fake server."""

from pathlib import Path

import pandas as pd

from services.atlas_ai.bench.harness import run_benchmark
from services.atlas_ai.bench.providers import (
    AnthropicProvider,
    GeminiProvider,
    OllamaProvider,
    OpenAIProvider,
)
from services.atlas_ai.bench.summary import summarize
from services.atlas_ai.evals.golden import load_golden

BASE = "http://127.0.0.1:8500"  # fake_server.py; drop base URLs for real providers

ollama_native = OllamaProvider(host=f"{BASE}/ollama")
ollama_openai = OpenAIProvider("ollama-v1", base_url=f"{BASE}/ollama/v1", api_key="x")
targets = [
    (ollama_native, "fake-local-8b-q4"),
    (ollama_openai, "fake-local-14b-q4"),
    (OpenAIProvider(base_url=f"{BASE}/openai/v1", api_key="test"), "fake-mini"),
    (AnthropicProvider(base_url=f"{BASE}/anthropic", api_key="test"), "fake-sonnet"),
    (GeminiProvider(api_key="test", base_url=f"{BASE}/gemini"), "fake-flash"),
]

cases = load_golden(Path("data/eval/atlas_golden.jsonl"), Path("data/docs"))
out = Path("results/bench.jsonl")
out.parent.mkdir(exist_ok=True)
out.unlink(missing_ok=True)
run_benchmark(targets, cases, Path("data/docs"), out, repeats=2)

pd.set_option("display.width", 88)
pd.set_option("display.max_columns", 12)
pd.set_option("display.precision", 2)
print(summarize(out).reset_index(level=0, drop=True))
