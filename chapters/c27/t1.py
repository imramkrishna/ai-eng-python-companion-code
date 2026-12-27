import json
from openai import OpenAI
from anthropic import Anthropic
from pydantic import BaseModel
from fake_llm import *

f = FakeLLM()
oc = OpenAI(api_key="sk-test", http_client=f.client())
f.add_json(openai_text("PM2.5 is fine particulate matter."))
r = oc.responses.create(model="gpt-5.4-mini", instructions="Be brief.", input="What is PM2.5?", max_output_tokens=200, temperature=0.2)
print(r.output_text, r.usage.input_tokens, r.usage.output_tokens, r.model, r.status)
print(json.dumps(f.requests[-1]))
print(dict(f.headers[-1]))
f.add_json(chat_text("Hi"))
c = oc.chat.completions.create(model="gpt-5.4-mini", messages=[{"role":"system","content":"x"},{"role":"user","content":"y"}], max_completion_tokens=100)
print(c.choices[0].message.content, c.usage, c.choices[0].finish_reason)
ac = Anthropic(api_key="sk-ant-test", http_client=f.client())
f.add_json(anthropic_text("Hello from Claude"))
m = ac.messages.create(model="claude-sonnet-5-5", max_tokens=300, system="Be brief.", messages=[{"role":"user","content":"Hi"}], output_config={"effort": "low"})
print(m.content[0].text, m.usage, m.stop_reason)
print(json.dumps(f.requests[-1])); print(f.headers[-1].get("x-api-key"), f.headers[-1].get("anthropic-version"))
# streaming
f.add_sse(openai_stream(["Kath","mandu ", "air"]))
with oc.responses.stream(model="m", input="x") as s:
    for ev in s:
        if ev.type=="response.output_text.delta": print("D", ev.delta)
    fr = s.get_final_response(); print("final", fr.output_text, fr.usage.output_tokens)
f.add_sse(openai_stream(["a","b"]))
st = oc.responses.create(model="m", input="x", stream=True)
for ev in st: print(ev.type)
f.add_sse(anthropic_stream(["Hel","lo"]))
with ac.messages.stream(model="claude-sonnet-5-5", max_tokens=100, messages=[{"role":"user","content":"x"}]) as s:
    for t in s.text_stream: print("T", t)
    fm = s.get_final_message(); print(fm.content[0].text, fm.usage)
