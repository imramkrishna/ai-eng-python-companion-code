from openai import OpenAI

from fake_llm import FakeLLM, openai_text
from first_call import ask


def test_ask_sends_instructions_and_returns_text():
    fake = FakeLLM()
    fake.add_json(openai_text("PM2.5 is fine particulate matter."))
    client = OpenAI(api_key="test-key", http_client=fake.client())

    answer = ask(client, "What is PM2.5?", model="gpt-5.4-mini")

    assert answer == "PM2.5 is fine particulate matter."
    sent = fake.requests[0]
    assert sent["input"] == "What is PM2.5?"
    assert sent["max_output_tokens"] == 300
    assert "Atlas" in sent["instructions"]
