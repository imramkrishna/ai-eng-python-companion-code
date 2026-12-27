"""Forge cross-site POSTs, then do it properly with a token."""

import django

django.setup()

from django.contrib.auth import get_user_model  # noqa: E402
from django.test import Client  # noqa: E402

asha = get_user_model().objects.get(username="asha")
browser = Client(enforce_csrf_checks=True)  # behave like a real browser
browser.force_login(asha)  # Asha is logged in; her session cookie is set

# The attacker's page auto-submits a form: the browser attaches the cookie,
# but the attacker cannot read or guess Asha's CSRF token.
forged = {"email": "attacker@evil.example"}
for url in ["/account/email-bad/", "/account/email/"]:
    response = browser.post(url, forged, headers={"origin": "https://evil.example"})
    print(url, response.status_code, response.reason_phrase)

# The real page: GET it, read the csrftoken cookie, echo it back in a header.
browser.get("/")
token = browser.cookies["csrftoken"].value
response = browser.post(
    "/account/email/",
    {"email": "asha@pulselabs.example"},
    headers={"x-csrftoken": token, "origin": "http://testserver"},
)
print("with token:", response.status_code, response.content)
