"""Create a demo analyst and ingest the Pulse Labs docs for them.

In the finished app, uploads go through Celery (Chapter 25); the skeleton calls
the same /v1/ingest endpoint directly so it needs no broker.
"""

from pathlib import Path

import httpx
from django.conf import settings
from django.core.management.base import BaseCommand

from accounts.models import User


class Command(BaseCommand):
    help = "Create users asha (with the docs) and bikash (none); ingest the docs"

    def add_arguments(self, parser):
        parser.add_argument("docs_dir", type=Path)

    def handle(self, *args, docs_dir: Path, **options):
        for name, role in [("asha", "analyst"), ("bikash", "viewer")]:
            user, _ = User.objects.get_or_create(username=name, role=role)
            user.set_password("demo-pass-123")
            user.save()
        user = User.objects.get(username="asha")  # only asha owns documents
        headers = {"X-Service-Token": settings.ATLAS_SERVICE_TOKEN}
        for doc_id, path in enumerate(sorted(docs_dir.glob("*.md")), start=1):
            body = {
                "document_id": doc_id,
                "path": str(path.resolve()),
                "owner_id": user.id,
            }
            url = f"{settings.ATLAS_AI_URL}/v1/ingest"
            resp = httpx.post(url, json=body, headers=headers, timeout=30)
            resp.raise_for_status()
            self.stdout.write(f"{path.name:<38} {resp.json()['chunks']:>2} chunks")
