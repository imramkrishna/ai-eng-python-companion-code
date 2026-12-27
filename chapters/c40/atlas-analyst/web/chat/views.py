from django.shortcuts import get_object_or_404
from rest_framework import status
from rest_framework.decorators import api_view
from rest_framework.response import Response

from .ai_client import AtlasUnavailable, ask_atlas
from .models import Conversation, Message


@api_view(["POST"])
def create_conversation(request):
    title = str(request.data.get("title", "New conversation"))[:200]
    conv = Conversation.objects.create(owner=request.user, title=title)
    return Response({"id": conv.id, "title": conv.title}, status.HTTP_201_CREATED)


@api_view(["POST"])
def post_message(request, pk: int):
    # Tenancy check: someone else's conversation is a 404, not a 403.
    conv = get_object_or_404(Conversation, pk=pk, owner=request.user)
    question = str(request.data.get("content", "")).strip()
    if not 3 <= len(question) <= 2000:
        return Response({"detail": "content must be 3-2000 characters"}, 400)
    Message.objects.create(conversation=conv, role="user", content=question)
    try:
        result = ask_atlas(question, owner_id=request.user.id)
    except AtlasUnavailable:
        return Response({"detail": "Atlas is unavailable, try again"}, 503)
    reply = Message.objects.create(
        conversation=conv,
        role="assistant",
        content=result["answer"],
        citations=result["citations"],
    )
    return Response(
        {
            "id": reply.id,
            "content": reply.content,
            "citations": reply.citations,
            "route": result["route"],
            "trace": result["trace"],
        },
        status.HTTP_201_CREATED,
    )
