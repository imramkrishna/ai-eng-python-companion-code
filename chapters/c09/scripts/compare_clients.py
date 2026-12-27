import httpx
import requests

URL = "http://127.0.0.1:8009/bulletin/2025-12-05.html"

r = requests.get(URL, timeout=10)
print("requests:", r.status_code, r.headers["Content-Type"], r.encoding)
print("  title:", repr(r.text[r.text.find("<h1>") + 4 :][:12]))

h = httpx.get(URL, timeout=10)
print("httpx:   ", h.status_code, h.headers["Content-Type"], h.encoding)
print("  title:", repr(h.text[h.text.find("<h1>") + 4 :][:12]))

print("requests guesses:", r.apparent_encoding)
