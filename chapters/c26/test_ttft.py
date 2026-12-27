import httpx, json
from ttft import stream_timing
lines = [json.dumps({"message":{"content":w},"done":False}) for w in ["Vehicle"," exhaust",","," brick"," kilns"]] + [json.dumps({"message":{"content":""},"done":True})]
h = lambda r: httpx.Response(200, content="\n".join(lines).encode())
with httpx.Client(base_url="http://x", transport=httpx.MockTransport(h)) as c:
    print(stream_timing(c,"m","p"))
