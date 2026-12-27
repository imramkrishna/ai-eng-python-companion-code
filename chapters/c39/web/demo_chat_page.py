"""Drive the HTMX chat page with Django's test client."""

import os

import django

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "atlas_web.settings")
django.setup()

from django.test import Client  # noqa: E402

from accounts.models import User  # noqa: E402
from chat.models import Conversation  # noqa: E402

User.objects.filter(username="sita").delete()
sita = User.objects.create_user("sita", password="pw-sita-123", role="analyst")
conversation = Conversation.objects.create(owner=sita, title="New chat")

client = Client()
client.force_login(sita)
page = client.get(f"/chat/{conversation.pk}/")
print("GET page:", page.status_code, page["Content-Type"])

htmx = {"HTTP_HX_REQUEST": "true"}
url = f"/chat/{conversation.pk}/messages/"
r = client.post(url, {"question": "How often are API keys rotated?"}, **htmx)
print("POST question:", r.status_code)
print(r.content.decode().strip())

r = client.post(url, {"question": "?"}, **htmx)
print("POST too short:", r.status_code, r["HX-Retarget"], r["HX-Reswap"])
errors = [ln.strip() for ln in r.content.decode().splitlines() if 'class="error"' in ln]
print(*errors)
