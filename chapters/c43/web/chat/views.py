from django.contrib.auth.decorators import login_required
from django.http import HttpRequest, HttpResponse, StreamingHttpResponse
from django.shortcuts import get_object_or_404, render
from django.views.decorators.http import require_POST

from .models import Conversation, Message
from .streaming import fake_answer_stream


@login_required
def conversation_detail(request: HttpRequest, pk: int) -> HttpResponse:
    conversation = get_object_or_404(Conversation, pk=pk, owner=request.user)
    return render(
        request,
        "chat/conversation.html",
        {
            "conversation": conversation,
            "conversations": Conversation.objects.filter(owner=request.user),
        },
    )


@login_required
@require_POST
def stream_answer(request: HttpRequest, pk: int) -> StreamingHttpResponse:
    get_object_or_404(Conversation, pk=pk, owner=request.user)
    question = request.POST.get("question", "")
    response = StreamingHttpResponse(
        fake_answer_stream(question), content_type="text/event-stream"
    )
    response["Cache-Control"] = "no-store"
    response["X-Accel-Buffering"] = "no"
    return response


@login_required
@require_POST
def message_feedback(request: HttpRequest, pk: int) -> HttpResponse:
    message = get_object_or_404(
        Message, pk=pk, conversation__owner=request.user, role="assistant"
    )
    message.feedback = 1 if request.POST.get("value") == "up" else -1
    message.save(update_fields=["feedback"])
    return HttpResponse(status=204)
