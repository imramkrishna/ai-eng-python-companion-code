#!from django.test.utils import setup_test_environment
setup_test_environment()

from django.test import Client

client = Client()
response = client.post(
    "/accounts/login/", {"username": "asha", "password": "correct-horse-42"}
)
response.status_code, response.url

print(response.cookies["sessionid"].output()[:44], "...")
print(response.cookies["sessionid"].output()[-56:])

from django.contrib.sessions.models import Session
key = response.cookies["sessionid"].value
Session.objects.get(session_key=key).get_decoded()

r = client.get("/api/v1/documents/999999/", headers={"X-Request-ID": "req-7f3a"})
r.status_code, r.json()
