from langgraph.store.memory import InMemoryStore

from fake_embed import DIMS, embed

store = InMemoryStore(index={"dims": DIMS, "embed": embed, "fields": ["text"]})

user = ("memories", "user-42")  # one namespace per user
store.put(user, "units", {"text": "Prefers PM2.5 in µg/m³, never AQI numbers"})
store.put(user, "city", {"text": "Works on the Dharan station, asks about Dharan"})
store.put(user, "format", {"text": "Wants short answers with a table at the end"})
store.put(("memories", "user-7"), "city", {"text": "Only cares about Pokhara"})

item = store.get(user, "city")
print("get:", item.key, item.value)
print("namespace:", item.namespace, "updated:", item.updated_at.date())

print("\nsearch query='which station does the user work on':")
for hit in store.search(user, query="which station does the user work on", limit=2):
    print(f"  {hit.score:.2f}  {hit.key:7} {hit.value['text']}")

print("\nsearch prefix ('memories',) with no query:")
for hit in store.search(("memories",)):
    print(f"  {'/'.join(hit.namespace):16} {hit.key}")

print("\nnamespaces:", store.list_namespaces(prefix=("memories",)))
store.delete(user, "format")
print("after delete:", store.get(user, "format"))
