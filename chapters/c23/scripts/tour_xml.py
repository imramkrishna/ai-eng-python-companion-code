import json
from xml.etree.ElementTree import indent, tostring

from defusedxml.ElementTree import fromstring
from tour import login, reset, upload

reset()
asha = login("asha")
upload(asha, "aqi-guide.md")

as_json = asha.get("/api/v1/documents/1/")
as_xml = asha.get("/api/v1/documents/1/", HTTP_ACCEPT="application/xml")
for resp in (as_json, as_xml):
    print(resp.headers["Content-Type"], len(resp.content), "bytes")

doc = json.loads(as_json.content)  # JSON: types survive the trip
root = fromstring(as_xml.content)  # XML: everything is text
print(doc["size"], type(doc["size"]).__name__)
print(root.findtext("size"), type(root.findtext("size")).__name__)
print(doc["title"] == root.findtext("title"))

indent(root)  # pretty-print for the book
print(tostring(root, encoding="unicode"))
print(asha.get("/api/v1/documents/1/", HTTP_ACCEPT="text/csv").status_code)
