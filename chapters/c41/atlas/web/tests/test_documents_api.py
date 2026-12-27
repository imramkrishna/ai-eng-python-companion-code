from unittest import mock

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile

from documents.models import Document
from documents.tasks import process_document

pytestmark = pytest.mark.django_db


def test_list_query_count_is_constant(
    make_user, make_document, api_for, django_assert_num_queries
):
    asha = make_user("asha")
    for n in range(5):
        make_document(owner=asha, title=f"Runbook {n}")
    with django_assert_num_queries(2):  # one COUNT for pagination, one SELECT
        resp = api_for(asha).get("/api/v1/documents/")
    assert resp.data["count"] == 5


def test_other_users_documents_are_invisible(make_user, make_document, api_for):
    doc = make_document(owner=make_user("asha"))
    bikash = api_for(make_user("bikash"))
    assert bikash.get(f"/api/v1/documents/{doc.pk}/").status_code == 404


def test_rejects_unsupported_file_type(make_user, api_for):
    exe = SimpleUploadedFile("tool.exe", b"MZ", content_type="application/octet-stream")
    resp = api_for(make_user()).post(
        "/api/v1/documents/", {"file": exe}, format="multipart"
    )
    assert resp.status_code == 400
    assert "Unsupported type '.exe'" in str(resp.data)


def test_upload_enqueues_after_commit(
    make_user, api_for, django_capture_on_commit_callbacks
):
    file = SimpleUploadedFile("runbook.md", b"# Runbook", content_type="text/markdown")
    with mock.patch.object(process_document, "delay", autospec=True) as delay:
        with django_capture_on_commit_callbacks(execute=True) as callbacks:
            resp = api_for(make_user()).post(
                "/api/v1/documents/", {"file": file}, format="multipart"
            )
    assert resp.status_code == 201
    assert len(callbacks) == 1
    delay.assert_called_once_with(resp.data["id"])
    assert Document.objects.get().status == Document.Status.UPLOADED


@pytest.mark.django_db(transaction=True)  # real COMMITs; tables flushed afterward
def test_on_commit_fires_for_real(make_user, api_for):
    file = SimpleUploadedFile("runbook.md", b"# Runbook", content_type="text/markdown")
    with mock.patch.object(process_document, "delay", autospec=True) as delay:
        api_for(make_user()).post(
            "/api/v1/documents/", {"file": file}, format="multipart"
        )
    delay.assert_called_once()
