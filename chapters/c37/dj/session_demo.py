"""Session fixation: does logging in issue a fresh session key?"""

import django

django.setup()

from django.contrib.sessions.backends.db import SessionStore  # noqa: E402
from django.contrib.sessions.models import Session  # noqa: E402
from django.test import Client  # noqa: E402

# The attacker creates a session and plants its id in the victim's browser.
planted = SessionStore()
planted["theme"] = "dark"
planted.create()
victim = Client()
victim.cookies["sessionid"] = planted.session_key
print("planted key :", planted.session_key)

victim.post("/login/", {"username": "asha", "password": "correct-horse-42"})
new_key = victim.cookies["sessionid"].value
print("after login :", new_key)
print(
    "planted key still valid?", Session.objects.filter(pk=planted.session_key).exists()
)
print("theme kept?  ", SessionStore(new_key).get("theme"))

victim.post("/logout/")
print("after logout, session row exists?", Session.objects.filter(pk=new_key).exists())
