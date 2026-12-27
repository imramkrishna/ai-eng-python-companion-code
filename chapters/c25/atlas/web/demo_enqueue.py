import os
import time
import uuid

import django

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "atlas_web.settings")
django.setup()

from celery.result import AsyncResult  # noqa: E402

from accounts.models import User  # noqa: E402
from documents.models import Document  # noqa: E402
from documents.tasks import process_document  # noqa: E402

user, _ = User.objects.get_or_create(username="sita", defaults={"role": "analyst"})
doc = Document.objects.create(
    owner=user,
    title="Pipeline runbook",
    file="documents/2026/12/pipeline-runbook.md",
)
request_id = uuid.uuid4().hex[:12]
result = process_document.apply_async(args=[doc.pk], headers={"request_id": request_id})
print(f"enqueued task {result.id} for document {doc.pk} (rid={request_id})")

seen = None
while not result.ready():
    doc.refresh_from_db()
    if (result.state, doc.status) != seen:
        seen = (result.state, doc.status)
        print(f"  task={result.state:<8} document={doc.status}")
    time.sleep(0.2)
doc.refresh_from_db()
print(f"  task={result.state:<8} document={doc.status}")
print("result:", result.get(timeout=1), "| chunks in DB:", doc.chunk_count)
