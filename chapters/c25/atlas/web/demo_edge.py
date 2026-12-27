import os
import time

import django

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "atlas_web.settings")
django.setup()

from accounts.models import User  # noqa: E402
from documents.models import Document  # noqa: E402
from documents.tasks import process_document  # noqa: E402

# 1. Redeliver the task for a document that is already ready.
ready = Document.objects.filter(status=Document.Status.READY).first()
again = process_document.delay(ready.pk)
print("duplicate:", again.get(timeout=10))

# 2. A permanent error: the file is gone, so the service answers 422.
user = User.objects.get(username="sita")
doc = Document.objects.create(owner=user, title="Ghost", file="documents/missing.md")
bad = process_document.delay(doc.pk)
try:
    bad.get(timeout=10)
except Exception as exc:
    print("failed:", bad.state, type(exc).__name__)
time.sleep(0.5)  # on_failure runs just after the result is stored
doc.refresh_from_db()
print("document:", doc.status, "|", doc.error[:60])
