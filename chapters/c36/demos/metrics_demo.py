"""Make a few model calls, then scrape /metrics like Prometheus would."""

from fastapi.testclient import TestClient
from langchain_core.messages import HumanMessage

from services.atlas_ai.app import app
from services.atlas_ai.fakes import fake_chat_model
from services.atlas_ai.llm_calls import tracked_invoke

calls = [
    ("gpt-5.4-mini", 0.6, 1830, 96),
    ("gpt-5.4-mini", 1.3, 2410, 180),
    ("gpt-5.4", 3.1, 2950, 420),
]
for model_name, latency, tin, tout in calls:
    model = fake_chat_model(tokens_in=tin, tokens_out=tout)
    model.latency_s = latency
    tracked_invoke(model, [HumanMessage("q")], model_name=model_name)

broken = fake_chat_model()
broken.error = TimeoutError("provider timed out")
try:
    tracked_invoke(broken, [HumanMessage("q")], model_name="gpt-5.4-mini")
except Exception as exc:
    print("call failed:", type(exc).__name__)

text = TestClient(app).get("/metrics").text
for line in text.splitlines():
    if line.startswith("atlas_") and "_created" not in line:
        print(line)
