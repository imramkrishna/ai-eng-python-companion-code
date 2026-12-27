from django.core.files.uploadedfile import SimpleUploadedFile
from tour import DOCS_DIR, login, reset_users, show

reset_users()
asha, bikash = login("asha"), login("bikash")

print("--- upload")
for name in ["aqi-guide.md", "pipeline-runbook.md", "security-policy.md"]:
    with open(DOCS_DIR / name, "rb") as fh:
        resp = asha.post("/api/v1/documents/", {"file": fh}, format="multipart")
print(resp.headers["Location"])
show(resp)

print("--- bad upload")
bad = SimpleUploadedFile(
    "payload.exe", b"MZ\x90\x00", content_type="application/octet-stream"
)
resp = asha.post(
    "/api/v1/documents/", {"file": bad, "title": " x "}, format="multipart"
)
show(resp)

print("--- duplicate title")
with open(DOCS_DIR / "aqi-guide.md", "rb") as fh:
    resp = asha.post("/api/v1/documents/", {"file": fh}, format="multipart")
show(resp)

print("--- list page_size=2")
resp = asha.get("/api/v1/documents/", {"page_size": 2, "ordering": "title"})
data = resp.json()
print(resp.status_code, data["count"], data["next"], data["previous"])
print([d["title"] for d in data["results"]])

print("--- filter + search")
resp = asha.get("/api/v1/documents/", {"status": "uploaded", "search": "runbook"})
print([d["title"] for d in resp.json()["results"]])
resp = asha.get("/api/v1/documents/", {"status": "exploded"})
show(resp)

print("--- patch")
resp = asha.patch("/api/v1/documents/1/", {"title": "AQI Guide (2024 EPA)"})
show(resp, ["id", "title", "status"])
resp = asha.patch("/api/v1/documents/1/", {"status": "ready"})
show(resp, ["id", "title", "status"])

print("--- other user")
show(bikash.get("/api/v1/documents/1/"))
print(bikash.get("/api/v1/documents/").json()["count"])

print("--- action + delete")
from documents.models import Document

Document.objects.filter(pk=2).update(status="failed")
show(asha.post("/api/v1/documents/2/reprocess/"))
resp = asha.delete("/api/v1/documents/3/")
print(resp.status_code, repr(resp.content))
show(asha.delete("/api/v1/documents/3/"))
print("--- put not allowed")
show(asha.put("/api/v1/documents/1/", {"title": "x"}))
