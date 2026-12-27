"""Exploit the vulnerable views with Django's test client, then the fixed ones."""

import django

django.setup()

from django.contrib.auth import get_user_model  # noqa: E402
from django.test import Client  # noqa: E402

from notes.models import Note  # noqa: E402

User = get_user_model()
Note.objects.all().delete()
User.objects.all().delete()
asha = User.objects.create_user("asha", password="correct-horse-42")
bikash = User.objects.create_user("bikash", password="battery-staple-7")
Note.objects.create(owner=asha, title="Q3 sensor budget")
Note.objects.create(owner=bikash, title="Salary review (private)")

client = Client()
client.force_login(asha)
attack = "' OR 1=1 --"
for url in ["/notes/search-bad/", "/notes/search/"]:
    print(url, client.get(url, {"q": attack}).json())
