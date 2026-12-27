from django.db.models import Count
from django.shortcuts import get_object_or_404
from rest_framework import mixins, viewsets
from rest_framework.permissions import IsAuthenticated

from api.pagination import MessageCursorPagination
from api.permissions import IsOwner

from .models import Conversation, Message
from .serializers import (
    ConversationDetailSerializer,
    ConversationSerializer,
    MessageSerializer,
)


class ConversationViewSet(viewsets.ModelViewSet):
    permission_classes = [IsAuthenticated, IsOwner]
    http_method_names = ["get", "post", "patch", "delete", "head", "options"]
    search_fields = ["title"]
    ordering_fields = ["created_at", "title"]

    def get_queryset(self):
        if getattr(self, "swagger_fake_view", False):  # OpenAPI generation
            return Conversation.objects.none()
        qs = Conversation.objects.filter(owner=self.request.user)
        qs = qs.annotate(message_count=Count("messages"))
        if self.action == "retrieve":
            qs = qs.prefetch_related("messages")
        return qs

    def get_serializer_class(self):
        if self.action == "retrieve":
            return ConversationDetailSerializer
        return ConversationSerializer

    def perform_create(self, serializer: ConversationSerializer) -> None:
        serializer.save(owner=self.request.user)


class MessageViewSet(
    mixins.ListModelMixin, mixins.CreateModelMixin, viewsets.GenericViewSet
):
    """/conversations/<conversation_pk>/messages/ -- list and append only."""

    serializer_class = MessageSerializer
    pagination_class = MessageCursorPagination
    filter_backends = []  # cursor order is fixed; no ?ordering= here

    def get_throttles(self):
        if self.action == "create":
            self.throttle_scope = "chat"  # only sending a message costs tokens
        return super().get_throttles()

    def get_conversation(self) -> Conversation:
        if not hasattr(self, "_conversation"):
            self._conversation = get_object_or_404(
                Conversation,
                pk=self.kwargs["conversation_pk"],
                owner=self.request.user,
            )
        return self._conversation

    def get_queryset(self):
        if getattr(self, "swagger_fake_view", False):
            return Message.objects.none()
        return Message.objects.filter(conversation=self.get_conversation())

    def perform_create(self, serializer: MessageSerializer) -> None:
        serializer.save(conversation=self.get_conversation(), role=Message.Role.USER)
