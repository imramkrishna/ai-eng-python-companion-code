from asgiref.sync import sync_to_async
from channels.testing import WebsocketCommunicator
from django.contrib.auth.models import AnonymousUser

from accounts.models import User
from documents.consumers import DocumentStatusConsumer
from documents.live import push_status
from documents.models import Document


async def connect(user) -> WebsocketCommunicator:
    ws = WebsocketCommunicator(DocumentStatusConsumer.as_asgi(), "/ws/documents/")
    ws.scope["user"] = user  # what AuthMiddlewareStack sets from the session
    return ws


async def test_anonymous_is_refused():
    ws = await connect(AnonymousUser())
    assert await ws.connect() == (False, 4401)


async def test_owner_receives_row(transactional_db):
    sita = await User.objects.acreate_user("sita", password="pw")
    doc = await Document.objects.acreate(
        owner=sita, title="Security policy", status="ready", chunk_count=7
    )
    ws = await connect(sita)
    assert (await ws.connect())[0]
    await sync_to_async(push_status)(doc)  # what the Celery task calls
    html = await ws.receive_from(timeout=1)
    assert f'id="doc-{doc.pk}" hx-swap-oob="true"' in html
    assert '<td class="status ready">Ready</td>' in html
    await ws.disconnect()
