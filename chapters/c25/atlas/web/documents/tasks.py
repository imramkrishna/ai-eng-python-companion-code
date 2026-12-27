import logging
from datetime import timedelta

from celery import Task, shared_task
from django.db.models import Count
from django.utils import timezone

from .ai_client import AIServiceClient, AIServiceUnavailable
from .models import Document

log = logging.getLogger(__name__)


class DocumentTask(Task):
    """Marks the document failed once Celery gives up on it."""

    def on_failure(self, exc, task_id, args, kwargs, einfo) -> None:
        document_id = args[0] if args else kwargs["document_id"]
        Document.objects.filter(pk=document_id).update(
            status=Document.Status.FAILED, error=str(exc)[:1000]
        )


@shared_task(
    bind=True,
    base=DocumentTask,
    autoretry_for=(AIServiceUnavailable,),
    retry_backoff=2,  # delay ceilings 2s, 4s, 8s, ...
    retry_backoff_max=60,
    retry_jitter=True,
    max_retries=5,
)
def process_document(self, document_id: int) -> dict:
    request_id = self.request.get("request_id") or self.request.id
    # Claim the document unless it is already done: a duplicate delivery is a no-op.
    claimed = (
        Document.objects.filter(pk=document_id)
        .exclude(status=Document.Status.READY)
        .update(status=Document.Status.PROCESSING, error="")
    )
    if not claimed:
        log.info("rid=%s doc=%s ready or missing; skip", request_id, document_id)
        return {"document_id": document_id, "skipped": True}

    doc = Document.objects.get(pk=document_id)
    # attempts=1 inside a task: Celery owns the retry schedule.
    with AIServiceClient.from_settings(attempts=1) as client:
        result = client.ingest(doc.pk, doc.file.path, doc.owner_id, request_id)

    doc.status = Document.Status.READY
    doc.chunk_count = result.chunks
    doc.save(update_fields=["status", "chunk_count", "updated_at"])
    log.info("rid=%s doc=%s ready with %d chunks", request_id, doc.pk, result.chunks)
    return {"document_id": doc.pk, "chunks": result.chunks}


STALE_AFTER = timedelta(minutes=10)


@shared_task
def requeue_stale_documents() -> int:
    """Re-enqueue documents whose task was lost (worker crash, deploy, flush)."""
    cutoff = timezone.now() - STALE_AFTER
    stale = list(
        Document.objects.filter(
            status__in=[Document.Status.UPLOADED, Document.Status.PROCESSING],
            updated_at__lt=cutoff,
        ).values_list("pk", flat=True)
    )
    for pk in stale:
        process_document.delay(pk)
    log.info("requeued %d stale documents", len(stale))
    return len(stale)


@shared_task
def usage_report() -> dict[str, int]:
    counts = Document.objects.values_list("status").annotate(n=Count("pk"))
    return dict(counts)
