"""Stream an answer through Django's async view, with the AI stub mounted in-process."""

import asyncio
import os

import django

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "atlas_web.settings")
django.setup()

import httpx  # noqa: E402
from django.test import AsyncClient  # noqa: E402

from accounts.models import User  # noqa: E402
from chat import ai_stream  # noqa: E402
from chat.models import Message  # noqa: E402
from services.atlas_ai.stub import app as ai_app  # noqa: E402

# Route the view's httpx client to the FastAPI app, without a network hop.
ai_stream.make_client = lambda: httpx.AsyncClient(
    transport=httpx.ASGITransport(app=ai_app),
    base_url="http://atlas-ai",
    headers={"X-Service-Token": "dev-service-token"},
)


async def main() -> None:
    sita = await User.objects.aget(username="sita")
    question = await Message.objects.filter(role="user").alast()
    client = AsyncClient()
    await client.aforce_login(sita)

    response = await client.get(f"/chat/messages/{question.pk}/stream/")
    print(response.status_code, response["Content-Type"], response.streaming)
    chunks = [chunk.decode() async for chunk in response.streaming_content]
    print(len(chunks), "events")
    print("".join(chunks[:2]), "...", sep="")
    for line in chunks[-1].splitlines():  # the final event, trimmed for print
        print(line if len(line) <= 80 else line[:77] + "...")
    print(await Message.objects.filter(role="assistant").acount(), "assistant message")

    again = await client.get(f"/chat/messages/{question.pk}/stream/")
    replay = [chunk async for chunk in again.streaming_content]
    print("reconnect replays", len(replay), "event")


asyncio.run(main())
