from tour import PASSWORD, reset_users, show

from rest_framework.test import APIClient

reset_users()
client = APIClient()

show(client.get("/api/v1/documents/"))  # no credentials yet

resp = client.post("/api/v1/auth/token/", {"username": "asha", "password": PASSWORD})
tokens = resp.json()
print(resp.status_code, sorted(tokens), tokens["access"][:24] + "...")

client.credentials(HTTP_AUTHORIZATION=f"Bearer {tokens['access']}")
show(client.get("/api/v1/documents/"))

resp = client.post("/api/v1/auth/token/refresh/", {"refresh": tokens["refresh"]})
print(resp.status_code, sorted(resp.json()))
