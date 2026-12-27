import os
import time

import django

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "atlas_web.settings")
django.setup()

from django.db import transaction  # noqa: E402

from accounts.models import User  # noqa: E402
from documents.models import Document  # noqa: E402
from documents.services import enqueue_processing  # noqa: E402
from documents.tasks import process_document  # noqa: E402

user = User.objects.get(username="sita")
FILE = "documents/2026/12/pipeline-runbook.md"


def upload(title: str, use_on_commit: bool) -> Document:
    with transaction.atomic():
        doc = Document.objects.create(owner=user, title=title, file=FILE)
        if use_on_commit:
            enqueue_processing(doc, request_id=f"rid-{title}")
        else:
            process_document.delay(doc.pk)  # BUG: the row is not committed yet
        time.sleep(1)  # the rest of the view: audit log, emails, ...
    return doc


for title, flag in (("naive", False), ("on-commit", True)):
    doc = upload(title, flag)
    time.sleep(2)
    doc.refresh_from_db()
    print(f"{title:<10} -> {doc.status}")
