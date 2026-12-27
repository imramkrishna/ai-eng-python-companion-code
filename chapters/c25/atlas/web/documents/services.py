from django.db import transaction

from .models import Document
from .tasks import process_document


def enqueue_processing(document: Document, request_id: str | None = None) -> None:
    """Queue ingestion once the surrounding transaction has committed."""
    headers = {"request_id": request_id} if request_id else {}
    transaction.on_commit(
        lambda: process_document.apply_async(args=[document.pk], headers=headers)
    )
