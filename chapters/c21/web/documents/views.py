from django.contrib.auth.decorators import login_required
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib.messages.views import SuccessMessageMixin
from django.http import HttpRequest, HttpResponse, JsonResponse
from django.shortcuts import get_object_or_404, render
from django.utils import timezone
from django.views.decorators.http import require_GET
from django.views.generic import CreateView, DetailView, ListView

from .forms import DocumentSearchForm, DocumentUploadForm
from .models import Document

RECENT_KEY = "recent_documents"
RECENT_LIMIT = 5


def remember_recent(request: HttpRequest, document: Document) -> None:
    """Keep the ids of the last few documents viewed in the session."""
    recent = [pk for pk in request.session.get(RECENT_KEY, []) if pk != document.pk]
    recent.insert(0, document.pk)
    request.session[RECENT_KEY] = recent[:RECENT_LIMIT]


def recent_documents(request: HttpRequest) -> list[Document]:
    ids = request.session.get(RECENT_KEY, [])
    by_id = Document.objects.filter(owner=request.user, pk__in=ids).in_bulk()
    return [by_id[pk] for pk in ids if pk in by_id]


class DocumentListView(LoginRequiredMixin, ListView):
    model = Document
    paginate_by = 20

    def get_queryset(self):
        return Document.objects.filter(owner=self.request.user)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["recent"] = recent_documents(self.request)
        return context


class DocumentDetailView(LoginRequiredMixin, DetailView):
    model = Document

    def get_queryset(self):
        return Document.objects.filter(owner=self.request.user)

    def get(self, request, *args, **kwargs):
        response = super().get(request, *args, **kwargs)
        remember_recent(request, self.object)
        return response


class DocumentCreateView(LoginRequiredMixin, SuccessMessageMixin, CreateView):
    model = Document
    form_class = DocumentUploadForm
    success_message = "Uploaded “%(title)s”. Atlas will process it shortly."

    def form_valid(self, form):
        form.instance.owner = self.request.user
        return super().form_valid(form)


@login_required
@require_GET
def document_status(request: HttpRequest, pk: int) -> JsonResponse:
    document = get_object_or_404(Document, pk=pk, owner=request.user)
    return JsonResponse(
        {
            "id": document.pk,
            "title": document.title,
            "status": document.status,
            "created_at": timezone.localtime(document.created_at).isoformat(),
        }
    )


@login_required
def search(request: HttpRequest) -> HttpResponse:
    form = DocumentSearchForm(request.GET or None)
    results = Document.objects.none()
    if form.is_valid():
        results = Document.objects.filter(owner=request.user)
        if q := form.cleaned_data["q"]:
            results = results.filter(title__icontains=q)
        if status := form.cleaned_data["status"]:
            results = results.filter(status=status)
    return render(request, "documents/search.html", {"form": form, "results": results})


@login_required
def month_archive(request: HttpRequest, year: int, month: int) -> HttpResponse:
    if not 1 <= month <= 12:
        return HttpResponse("Month must be 1-12.", status=400)
    documents = Document.objects.filter(
        owner=request.user, created_at__year=year, created_at__month=month
    )
    context = {"documents": documents, "year": year, "month": month}
    return render(request, "documents/month_archive.html", context)
