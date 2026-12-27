"""Which headers does a production response carry?"""

import django

django.setup()

from django.test import Client  # noqa: E402

client = Client()
plain = client.get("/")
print("http :", plain.status_code, plain["Location"])
secure = client.get("/", secure=True)
for name in [
    "Strict-Transport-Security",
    "X-Content-Type-Options",
    "X-Frame-Options",
    "Referrer-Policy",
    "Cross-Origin-Opener-Policy",
]:
    print(f"{name}: {secure[name]}")
cookie = secure.cookies["csrftoken"]
print("csrftoken flags:", {k: v for k, v in cookie.items() if v and k != "expires"})
