import logging

import httpx
from django.contrib.auth.decorators import login_required
from django.http import (
    Http404,
    HttpRequest,
    HttpResponse,
    HttpResponseForbidden,
    StreamingHttpResponse,
)
from django.shortcuts import get_object_or_404, redirect, render
from django.template.loader import render_to_string
from django.utils.html import escape
from django.views.decorators.http import require_GET, require_POST

from .ai_stream import AIStreamError, ask_stream
from .forms import AskForm
from .models import Conversation, Message
from .sse import sse_event

log = logging.getLogger(__name__)


def render_fragment(template: str, context: dict) -> str:
    """Render a partial, dropping blank lines (each would cost a data: line)."""
    html = render_to_string(template, context)
    return "\n".join(line for line in html.splitlines() if line.strip())


@login_required
def conversation_list(request: HttpRequest) -> HttpResponse:
    latest = Conversation.objects.filter(owner=request.user).first()
    if latest is None:
        latest = Conversation.objects.create(owner=request.user, title="New chat")
    return redirect("chat:detail", pk=latest.pk)


@login_required
def conversation_detail(request: HttpRequest, pk: int) -> HttpResponse:
    conversation = get_object_or_404(Conversation, pk=pk, owner=request.user)
    context = {
        "conversation": conversation,
        "chat_messages": conversation.messages.all(),
        "form": AskForm(),
    }
    return render(request, "chat/conversation.html", context)


@require_POST
@login_required
def post_message(request: HttpRequest, pk: int) -> HttpResponse:
    conversation = get_object_or_404(Conversation, pk=pk, owner=request.user)
    form = AskForm(request.POST)
    if not form.is_valid():
        # Re-render the form with errors in place of the old one.
        response = render(
            request, "chat/_ask_form.html", {"form": form, "conversation": conversation}
        )
        response["HX-Retarget"] = "#ask-form"
        response["HX-Reswap"] = "outerHTML"
        return response

    question = conversation.messages.create(
        role=Message.Role.USER, content=form.cleaned_data["question"]
    )
    retitled = conversation.title == "New chat"
    if retitled:
        conversation.title = question.content[:60]
        conversation.save(update_fields=["title"])
    context = {"question": question, "conversation": conversation, "retitled": retitled}
    return render(request, "chat/_exchange.html", context)


@require_GET
async def stream_reply(request: HttpRequest, pk: int) -> HttpResponse:
    user = await request.auser()
    if not user.is_authenticated:
        return HttpResponseForbidden()
    question = await (
        Message.objects.select_related("conversation")
        .filter(pk=pk, role=Message.Role.USER, conversation__owner=user)
        .afirst()
    )
    if question is None:
        raise Http404("No such question")
    response = StreamingHttpResponse(
        relay_answer(question, user.pk), content_type="text/event-stream"
    )
    response["Cache-Control"] = "no-cache"
    response["X-Accel-Buffering"] = "no"  # tell nginx not to buffer the stream
    return response


async def relay_answer(question: Message, owner_id: int):
    later = Message.objects.filter(conversation_id=question.conversation_id)
    existing = await later.filter(pk__gt=question.pk, role="assistant").afirst()
    if existing:  # a reconnect after the answer was saved: just send it
        html = render_fragment("chat/_message.html", {"message": existing})
        yield sse_event("done", html)
        return

    history = [
        {"role": m.role, "content": m.content}
        async for m in later.filter(pk__lt=question.pk).order_by("-pk")[:10]
    ][::-1]
    answer = None
    try:
        async for event, data in ask_stream(question.content, owner_id, history):
            if event == "token":
                yield sse_event("token", escape(data["text"]))
            elif event == "answer":
                answer = data
    except (httpx.HTTPError, AIStreamError):
        log.exception("answer stream failed for message %s", question.pk)
        html = render_fragment("chat/_failed.html", {"question": question})
        yield sse_event("done", html)
        return

    reply = await Message.objects.acreate(
        conversation_id=question.conversation_id,
        role=Message.Role.ASSISTANT,
        content=answer["text"],
        citations=answer["citations"],
    )
    html = render_fragment("chat/_message.html", {"message": reply})
    yield sse_event("done", html)
