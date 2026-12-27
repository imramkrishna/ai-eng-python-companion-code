from django.core.files.uploadedfile import SimpleUploadedFile
from tour import login, reset, show, upload

reset()
asha = login("asha")
upload(asha, "aqi-guide.md")

exe = SimpleUploadedFile("payload.exe", b"MZ\x90\x00")
resp = asha.post(
    "/api/v1/documents/", {"file": exe, "title": " x "}, format="multipart"
)
show(resp)
show(upload(asha, "aqi-guide.md"), ["status", "errors"])
show(asha.get("/api/v1/documents/", {"status": "exploded"}), ["status", "errors"])
show(asha.put("/api/v1/documents/1/", {"title": "x"}), ["type", "detail"])
