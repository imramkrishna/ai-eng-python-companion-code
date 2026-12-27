from tour import login, reset, show, upload  # first: sets up Django

from documents.models import Document

reset()
asha, bikash = login("asha"), login("bikash")

for name in ["aqi-guide.md", "pipeline-runbook.md", "security-policy.md"]:
    resp = upload(asha, name)
print(resp.headers["Location"])
show(resp)

resp = asha.get("/api/v1/documents/", {"page_size": 2, "ordering": "title"})
page = resp.json()
print(page["count"], page["next"], page["previous"])
print([d["title"] for d in page["results"]])
resp = asha.get("/api/v1/documents/", {"status": "uploaded", "search": "runbook"})
print([d["title"] for d in resp.json()["results"]])

resp = asha.patch("/api/v1/documents/1/", {"title": "AQI Guide", "status": "ready"})
show(resp, ["id", "title", "status"])

Document.objects.filter(pk=2).update(status=Document.Status.FAILED)
show(asha.post("/api/v1/documents/2/reprocess/"))
print(asha.delete("/api/v1/documents/3/").status_code)

print(bikash.get("/api/v1/documents/1/").status_code)
print(bikash.get("/api/v1/documents/").json()["count"])
