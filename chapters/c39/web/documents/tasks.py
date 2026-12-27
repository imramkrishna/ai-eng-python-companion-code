import logging

from celery import shared_task

from .ai_client import AIServiceClient, AIServiceUnavailable
from .live import push_status
from .models import Document

log = logging.getLogger(__name__)


@shared_task(
    bind=True, autoretry_for=(AIServiceUnavailable,), retry_backoff=2, max_retries=5
)
def process_document(self, document_id: int) -> dict:
    claimed = (
        Document.objects.filter(pk=document_id)
        .exclude(status=Document.Status.READY)
        .update(status=Document.Status.PROCESSING, error="")
    )
    if not claimed:
        return {"document_id": document_id, "skipped": True}
    doc = Document.objects.get(pk=document_id)
    push_status(doc)  # "processing" reaches the browser at once

    try:
        with AIServiceClient.from_settings(attempts=1) as client:
            result = client.ingest(doc.pk, doc.file.path, doc.owner_id)
    except AIServiceUnavailable:
        raise  # Celery retries; the row keeps showing "processing"
    except Exception as exc:
        doc.status, doc.error = Document.Status.FAILED, str(exc)[:1000]
        doc.save(update_fields=["status", "error", "updated_at"])
        push_status(doc)
        raise

    doc.status, doc.chunk_count = Document.Status.READY, result.chunks
    doc.save(update_fields=["status", "chunk_count", "updated_at"])
    push_status(doc)
    log.info("doc=%s ready with %d chunks", doc.pk, result.chunks)
    return {"document_id": doc.pk, "chunks": result.chunks}
