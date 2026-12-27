from pathlib import Path

from pulse.context import Doc, Turn, build_context, count_tokens

docs_dir = Path("data/docs")
candidates = []
for name, score in [
    ("aqi-guide.md", 0.82),
    ("pipeline-runbook.md", 0.61),
    ("incident-2025-03-sensor-outage.md", 0.74),
    ("data-dictionary.md", 0.55),
    ("security-policy.md", 0.12),
]:
    text = (docs_dir / name).read_text(encoding="utf-8")
    candidates.append(Doc(name, text, score))
    print(f"{name:36} {count_tokens(text):5} tokens")

history = [
    Turn("user" if i % 2 == 0 else "assistant", f"Turn {i}: " + "word " * 60)
    for i in range(10)
]


def summarize(turns: list[Turn]) -> str:  # stand-in for an LLM summarizer
    return f"Earlier, the user and Atlas discussed {len(turns)} messages about AQI."


plan = build_context(
    system="You are Atlas, the Pulse Labs assistant. Answer only from <documents>.",
    question="Why is the daily category sometimes missing?",
    docs=candidates,
    history=history,
    budget=6000,
    summarize=summarize,
)
print("tokens:", plan.tokens(), "total:", sum(plan.tokens().values()))
print("order:", [d.source for d in plan.docs])
print("dropped:", plan.dropped)
