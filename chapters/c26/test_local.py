import httpx, json
from local_llm import ollama_chat
def handler(req):
    body=json.loads(req.content); assert body["stream"] is False and req.url.path=="/api/chat"
    return httpx.Response(200, json={"message":{"role":"assistant","content":"x"},"done":True,"eval_count":27,"eval_duration":690_000_000})
with httpx.Client(base_url="http://x", transport=httpx.MockTransport(handler)) as c:
    print(ollama_chat(c,"llama3.2:3b","hi"))
