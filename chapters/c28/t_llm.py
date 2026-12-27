import json
from openai import OpenAI
from fake_llm import FakeLLM, openai_text
from pulse.llm import openai_generate
api = FakeLLM()
api.add_json(openai_text("Hello from the fake."))
gen = openai_generate(OpenAI(api_key="k", http_client=api.client()))
print(gen("sys", "usr"))
print(api.requests[0])
