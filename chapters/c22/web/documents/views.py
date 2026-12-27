from django.contrib.auth.decorators import login_required, permission_required
from django.http import HttpRequest, HttpResponse, JsonResponse
from django.shortcuts import redirect, render
from django.views.decorators.http import require_POST

from .models import Document
from .permissions import get_document_for


@login_required
def document_list(request: HttpRequest) -> HttpResponse:
    documents = Document.objects.filter(owner=request.user)
    return render(request, "documents/list.html", {"documents": documents})


@login_required
def document_detail(request: HttpRequest, pk: int) -> HttpResponse:
    document = get_document_for(request.user, pk)
    return render(request, "documents/detail.html", {"document": document})


@require_POST
@login_required
@permission_required("documents.reprocess_document", raise_exception=True)
def document_reprocess(request: HttpRequest, pk: int) -> HttpResponse:
    document = get_document_for(request.user, pk)
    document.status = Document.Status.UPLOADED
    document.save(update_fields=["status"])
    return redirect(document)


def api_document_detail(request: HttpRequest, pk: int) -> JsonResponse:
    if not request.user.is_authenticated:
        return JsonResponse({"error": "Authentication required."}, status=401)
    document = get_document_for(request.user, pk)
    return JsonResponse(
        {"id": document.pk, "title": document.title, "status": document.status}
    )
