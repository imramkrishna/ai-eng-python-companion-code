"""Push document status changes to the owner's open browser tabs."""

from asgiref.sync import async_to_sync
from channels.layers import get_channel_layer
from django.template.loader import render_to_string

from .models import Document


def owner_group(user_id: int) -> str:
    return f"documents.user-{user_id}"


def push_status(document: Document) -> None:
    html = render_to_string("documents/_row.html", {"doc": document, "oob": True})
    async_to_sync(get_channel_layer().group_send)(
        owner_group(document.owner_id),
        {"type": "document.status", "html": html},
    )
