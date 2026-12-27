"""Autoescaping plus Django's built-in Content-Security-Policy middleware."""

import django

django.setup()

from django.test import Client  # noqa: E402

response = Client().get("/", {"q": "<script>alert(1)</script>"})
html = response.content.decode()
print([line.strip() for line in html.splitlines() if "searched" in line][0])
print([line.strip() for line in html.splitlines() if "nonce" in line][0])
for directive in response["Content-Security-Policy"].split("; "):
    print("  ", directive)
