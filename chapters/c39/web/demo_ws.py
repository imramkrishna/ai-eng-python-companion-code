"""Exercise the WebSocket consumer with Channels' test communicator."""

import asyncio
import os

import django

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "atlas_web.settings")
django.setup()

from asgiref.sync import sync_to_async  # noqa: E402
from channels.testing import WebsocketCommunicator  # noqa: E402
from django.contrib.auth.models import AnonymousUser  # noqa: E402

from accounts.models import User  # noqa: E402
from documents.consumers import DocumentStatusConsumer  # noqa: E402
from documents.live import push_status  # noqa: E402
from documents.models import Document  # noqa: E402


async def main() -> None:
    sita = await User.objects.aget(username="sita")
    doc = await Document.objects.acreate(
        owner=sita, title="Security policy", file="documents/security-policy.md"
    )
    app = DocumentStatusConsumer.as_asgi()

    anon = WebsocketCommunicator(app, "/ws/documents/")
    anon.scope["user"] = AnonymousUser()
    connected, code = await anon.connect()
    print("anonymous:", connected, code)

    ws = WebsocketCommunicator(app, "/ws/documents/")
    ws.scope["user"] = sita  # what AuthMiddlewareStack sets from the session
    connected, _ = await ws.connect()
    print("sita:", connected)

    doc.status, doc.chunk_count = Document.Status.READY, 7
    await doc.asave()
    await sync_to_async(push_status)(doc)  # what the Celery task calls
    print(await ws.receive_from(timeout=1))
    await ws.disconnect()


asyncio.run(main())
