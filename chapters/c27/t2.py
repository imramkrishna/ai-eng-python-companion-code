import json
from openai import OpenAI
from anthropic import Anthropic
from pydantic import BaseModel, Field
from fake_llm import *

class Obs(BaseModel):
    city: str
    pm2_5: float | None = Field(description="µg/m³")
    sky: str

f = FakeLLM()
oc = OpenAI(api_key="k", http_client=f.client())
f.add_json(openai_text(json.dumps({"city":"Kathmandu","pm2_5":48.0,"sky":"hazy"})))
r = oc.responses.parse(model="m", input="note", text_format=Obs)
print(repr(r.output_parsed)); print(json.dumps(f.requests[-1])[:900])
f.add_json(chat_text(json.dumps({"city":"Pokhara","pm2_5":None,"sky":"clear"})))
c = oc.chat.completions.parse(model="m", messages=[{"role":"user","content":"x"}], response_format=Obs)
print(repr(c.choices[0].message.parsed))
ac = Anthropic(api_key="k", http_client=f.client())
f.add_json(anthropic_text(json.dumps({"city":"Dharan","pm2_5":22.5,"sky":"clear"})))
m = ac.messages.parse(model="claude-sonnet-5-5", max_tokens=300, messages=[{"role":"user","content":"x"}], output_format=Obs)
print(repr(m.parsed_output)); print(json.dumps(f.requests[-1])[:900])
