import openai, httpx2, time
from openai import OpenAI
from fake_llm import *
f = FakeLLM()
err = {"error": {"message": "Rate limit reached for requests", "type": "requests", "code": "rate_limit_exceeded"}}
f.add_json(err, 429, {"retry-after": "1", "x-request-id": "req_abc"})
f.add_json(err, 429, {"retry-after-ms": "200"})
f.add_json(openai_text("ok"))
oc = OpenAI(api_key="k", http_client=f.client(), max_retries=3, timeout=20.0)
t=time.perf_counter(); r = oc.responses.create(model="m", input="x"); print(r.output_text, round(time.perf_counter()-t,1), [h["x-stainless-retry-count"] for h in f.headers])
f.add_json(err, 429, {"x-request-id": "req_abc"})
try:
    oc.with_options(max_retries=0).responses.create(model="m", input="x")
except openai.RateLimitError as e:
    print(type(e).__name__, e.status_code, e.request_id, e.message, e.body, isinstance(e, openai.APIStatusError))
def boom(req): raise httpx2.ReadTimeout("timed out", request=req)
oc2 = OpenAI(api_key="k", http_client=httpx2.Client(transport=httpx2.MockTransport(boom)), max_retries=0)
try: oc2.responses.create(model="m", input="x")
except openai.APITimeoutError as e: print(type(e).__mro__[:4], e)
f.add_json({"error":{"message":"Invalid model","type":"invalid_request_error"}}, 400)
try: oc.responses.create(model="bad", input="x")
except openai.BadRequestError as e: print(e.status_code, e.message)
print(openai.APITimeoutError.__mro__)
import inspect; print(inspect.signature(oc.with_options))
