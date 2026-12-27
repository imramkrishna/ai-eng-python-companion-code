from unittest import mock

import pytest

from atlas_web.celery import app as celery_app
from documents.ai_client import AIServiceClient, AIServiceError, IngestResult
from documents.models import Document
from documents.tasks import process_document

pytestmark = pytest.mark.django_db


@pytest.fixture
def eager_celery():
    """Run .delay() inline and re-raise task errors in the test."""
    keys = ("task_always_eager", "task_eager_propagates")
    old = {k: celery_app.conf[k] for k in keys}
    celery_app.conf.update(task_always_eager=True, task_eager_propagates=True)
    yield
    celery_app.conf.update(old)


@pytest.fixture
def ai_client():
    """Patch the class where tasks.py looks it up, with its real signatures."""
    with mock.patch("documents.tasks.AIServiceClient", autospec=True) as cls:
        client = cls.from_settings.return_value.__enter__.return_value
        yield client


def test_process_document_marks_ready(make_document, eager_celery, ai_client):
    doc = make_document()
    ai_client.ingest.return_value = IngestResult(document_id=doc.pk, chunks=12)

    result = process_document.delay(doc.pk)

    assert result.get() == {"document_id": doc.pk, "chunks": 12}
    doc.refresh_from_db()
    assert (doc.status, doc.chunk_count) == (Document.Status.READY, 12)
    ai_client.ingest.assert_called_once_with(
        doc.pk, doc.file.path, doc.owner_id, mock.ANY
    )


def test_permanent_error_marks_failed(make_document, ai_client):
    doc = make_document()
    ai_client.ingest.side_effect = AIServiceError("/v1/ingest -> 422 empty file")

    result = process_document.apply(args=[doc.pk])  # local run, no broker

    assert result.failed()
    doc.refresh_from_db()
    assert doc.status == Document.Status.FAILED
    assert "422" in doc.error


def test_ready_document_is_skipped(make_document, ai_client):
    doc = make_document(status=Document.Status.READY)
    assert process_document.apply(args=[doc.pk]).get()["skipped"] is True
    ai_client.ingest.assert_not_called()


def test_autospec_catches_wrong_signature():
    fake = mock.create_autospec(AIServiceClient, instance=True)
    with pytest.raises(TypeError, match="missing a required argument: 'owner_id'"):
        fake.ingest(1, "/tmp/a.md")  # forgot owner_id
