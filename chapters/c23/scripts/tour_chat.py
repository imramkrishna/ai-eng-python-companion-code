from tour import login, reset, show  # first: sets up Django

from chat.models import Message

reset()
asha, bikash = login("asha"), login("bikash")

resp = asha.post(
    "/api/v1/conversations/",
    {"title": "Winter PM2.5", "first_message": "Which city had the worst January?"},
)
show(resp)
messages_url = resp.json()["messages_url"]

# Stand-in for the assistant reply that Chapter 30 generates with RAG
Message.objects.create(
    conversation_id=1,
    role=Message.Role.ASSISTANT,
    content="Kathmandu, with a mean PM2.5 of 78 µg/m³.",
    citations=[{"document_id": 1, "chunk_index": 3}],
)
for question in ["And Pokhara?", "What does 'Unhealthy' mean?"]:
    resp = asha.post(messages_url, {"content": question})
show(resp)

page = asha.get(messages_url, {"page_size": 2}).json()
print(page["next"][:60] + "...", page["previous"])
print([m["role"] for m in page["results"]])
page2 = asha.get(page["next"]).json()
print([m["content"] for m in page2["results"]])

detail = asha.get("/api/v1/conversations/1/").json()
print(detail["message_count"], detail["messages"][1]["citations"])
print(bikash.post(messages_url, {"content": "let me in"}).status_code)

codes = [asha.post(messages_url, {"content": f"q{i}"}).status_code for i in range(9)]
print(codes)
resp = asha.post(messages_url, {"content": "one more"})
print(resp.headers["Retry-After"])
show(resp, ["type", "status", "detail"])
