import os

from pydantic_ai import Agent, ModelMessagesTypeAdapter
from pydantic_ai.models.test import TestModel

MODEL = os.environ.get("ATLAS_MODEL", "openai:gpt-5.4-mini")

agent = Agent(MODEL, instructions="Answer in one sentence.", defer_model_check=True)

with agent.override(model=TestModel(custom_output_text="Dharan is in Koshi.")):
    first = agent.run_sync("Which province is Dharan in?")
    print(first.output)
    follow_up = agent.run_sync(
        "And its elevation?", message_history=first.all_messages()
    )

history = follow_up.all_messages()
print(len(first.all_messages()), "->", len(history), "messages")
blob = follow_up.all_messages_json()  # bytes, ready for a jsonb column
restored = ModelMessagesTypeAdapter.validate_json(blob)
print(type(blob).__name__, len(blob), "bytes; round-trip equal:", restored == history)
