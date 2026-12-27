"""Cold start vs warm: why the harness discards a warm-up call."""

from pathlib import Path

from services.atlas_ai.bench.harness import build_prompt, run_call
from services.atlas_ai.bench.providers import OllamaProvider
from services.atlas_ai.evals.golden import load_golden

cases = load_golden(Path("data/eval/atlas_golden.jsonl"))
provider = OllamaProvider(host="http://127.0.0.1:8500/ollama")
case = cases[8]  # q09: the freshness SLO
prompt = build_prompt(case, Path("data/docs"))
for label in ("cold", "warm", "warm"):
    r = run_call(provider, "fake-local-8b-q4", case, prompt)
    t = provider.server_timings
    print(
        f"{label}: ttft {r.ttft_s:.2f}s total {r.total_s:.2f}s "
        f"| server eval {t['eval_ns'] / 1e9:.2f}s for {r.output_tokens} tokens "
        f"= {r.decode_tps:.1f} tok/s"
    )
