from tour import login, reset_users, show

reset_users()
asha, bikash = login("asha"), login("bikash")

print("--- create")
resp = asha.post(
    "/api/v1/conversations/",
    {"title": "Winter PM2.5", "first_message": "Which city had the worst January?"},
)
show(resp)
messages_url = resp.json()["messages_url"]
from chat.models import Message

Message.objects.create(
    conversation_id=1,
    role="assistant",
    content="Kathmandu.",
    citations=[{"document_id": 1, "chunk_index": 3}],
)

print("--- append")
for q in ["And in Pokhara?", "What does 'Unhealthy' mean?", "Thanks!"]:
    resp = asha.post(messages_url, {"content": q})
show(resp)
show(asha.post(messages_url, {"content": "   "}))

print("--- cursor page")
resp = asha.get(messages_url, {"page_size": 2})
page = resp.json()
print(resp.status_code, page["next"], page["previous"])
print([m["content"] for m in page["results"]])
page2 = asha.get(page["next"]).json()
print([m["content"] for m in page2["results"]], page2["previous"] is not None)

print("--- detail")
resp = asha.get("/api/v1/conversations/1/")
d = resp.json()
d["messages"] = d["messages"][:2]
import json

print(json.dumps(d, indent=2))
print("--- list")
show(asha.get("/api/v1/conversations/"))

print("--- other user")
show(bikash.get(messages_url))
show(bikash.post(messages_url, {"content": "let me in"}))

print("--- throttle")
codes = [asha.post(messages_url, {"content": f"q{i}"}).status_code for i in range(6)]
print(codes)
resp = asha.post(messages_url, {"content": "one more"})
print(resp.headers["Retry-After"])
show(resp)
