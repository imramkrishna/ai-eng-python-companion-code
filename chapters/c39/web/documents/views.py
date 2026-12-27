from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.http import HttpRequest, HttpResponse
from django.shortcuts import get_object_or_404, render
from django.views.decorators.http import require_POST

from .forms import DocumentUploadForm
from .models import Document
from .tasks import process_document

STOP_POLLING = 286  # htmx stops an "every Ns" trigger on this status


@login_required
def document_list(request: HttpRequest) -> HttpResponse:
    documents = Document.objects.filter(owner=request.user)
    context = {"documents": documents, "form": DocumentUploadForm()}
    return render(request, "documents/list.html", context)


@require_POST
@login_required
def document_upload(request: HttpRequest) -> HttpResponse:
    form = DocumentUploadForm(request.POST, request.FILES)
    if not form.is_valid():
        response = render(request, "documents/_upload_form.html", {"form": form})
        response["HX-Retarget"] = "#upload-form"
        response["HX-Reswap"] = "outerHTML"
        return response
    doc = form.save(commit=False)
    doc.owner = request.user  # never from the form
    doc.save()
    transaction.on_commit(lambda: process_document.delay(doc.pk))
    return render(request, "documents/_row.html", {"doc": doc})


@login_required
def document_row(request: HttpRequest, pk: int) -> HttpResponse:
    doc = get_object_or_404(Document, pk=pk, owner=request.user)
    response = render(request, "documents/_row.html", {"doc": doc})
    if doc.is_settled:
        response.status_code = STOP_POLLING
    return response
