from drf_spectacular.utils import extend_schema, inline_serializer
from rest_framework import serializers, status, viewsets
from rest_framework.decorators import action
from rest_framework.parsers import FormParser, JSONParser, MultiPartParser
from rest_framework.permissions import IsAuthenticated
from rest_framework.renderers import BrowsableAPIRenderer, JSONRenderer
from rest_framework.response import Response

from api.permissions import IsOwner
from api.renderers import XMLRenderer

from .models import Document
from .serializers import DocumentSerializer


class DocumentViewSet(viewsets.ModelViewSet):
    serializer_class = DocumentSerializer
    permission_classes = [IsAuthenticated, IsOwner]
    parser_classes = [MultiPartParser, FormParser, JSONParser]
    renderer_classes = [JSONRenderer, BrowsableAPIRenderer, XMLRenderer]
    http_method_names = ["get", "post", "patch", "delete", "head", "options"]
    filterset_fields = ["status"]
    search_fields = ["title"]
    ordering_fields = ["created_at", "title"]

    def get_queryset(self):
        if getattr(self, "swagger_fake_view", False):  # OpenAPI generation
            return Document.objects.none()
        # Scope every query to the caller: other users' rows simply do not exist.
        return Document.objects.filter(owner=self.request.user).select_related("owner")

    def perform_create(self, serializer: DocumentSerializer) -> None:
        serializer.save(owner=self.request.user)

    @extend_schema(
        request=None,
        responses={
            202: inline_serializer("Reprocess", {"status": serializers.CharField()})
        },
    )
    @action(detail=True, methods=["post"])
    def reprocess(self, request, pk=None):
        document = self.get_object()
        document.status = Document.Status.UPLOADED
        document.save(update_fields=["status"])
        # Chapter 25 enqueues documents.tasks.process_document here.
        return Response({"status": document.status}, status=status.HTTP_202_ACCEPTED)
