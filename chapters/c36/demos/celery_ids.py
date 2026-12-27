import structlog
from celery import Celery

import web.celery_logging  # noqa: F401  (connects the signal handlers)
from services.atlas_ai.observability import configure_logging

configure_logging("atlas-worker")
app = Celery("atlas_web", broker="redis://localhost:6379/4")
app.conf.worker_redirect_stdouts = False
log = structlog.get_logger()


@app.task(name="documents.tasks.process_document")
def process_document(document_id: int) -> str:
    log.info("processing", document_id=document_id)
    return "ok"


if __name__ == "__main__":
    structlog.contextvars.bind_contextvars(request_id="c2d9cf628047")
    r = process_document.delay(42)
    print(r.id)
