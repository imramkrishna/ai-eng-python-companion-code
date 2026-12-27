import json

from defusedxml.ElementTree import fromstring
from tour import DOCS_DIR, login, reset_users

reset_users()
asha = login("asha")
with open(DOCS_DIR / "aqi-guide.md", "rb") as fh:
    asha.post("/api/v1/documents/", {"file": fh}, format="multipart")

as_json = asha.get("/api/v1/documents/1/")
as_xml = asha.get("/api/v1/documents/1/", HTTP_ACCEPT="application/xml")
print(as_json.headers["Content-Type"], len(as_json.content), "bytes")
print(as_json.content.decode())
print(as_xml.headers["Content-Type"], len(as_xml.content), "bytes")
print(as_xml.content.decode())
print(asha.get("/api/v1/documents/1/?format=xml").headers["Content-Type"])

# Parsing both
doc = json.loads(as_json.content)
print(doc["size"], type(doc["size"]).__name__)
root = fromstring(as_xml.content)
print(root.findtext("size"), type(root.findtext("size")).__name__)
print(int(root.findtext("size")) == doc["size"])
r = asha.get("/api/v1/documents/1/", HTTP_ACCEPT="text/csv")
print(r.status_code, r.json()["title"] if False else r.content[:200])
