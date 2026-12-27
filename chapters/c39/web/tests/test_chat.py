import httpx
import pytest

from accounts.models import User
from chat import ai_stream
from chat.models import Conversation, Message
from services.atlas_ai.stub import app as ai_app

pytestmark = pytest.mark.django_db(transaction=True)


@pytest.fixture
def sita():
    return User.objects.create_user("sita", password="pw")


@pytest.fixture
def question(sita):
    conversation = Conversation.objects.create(owner=sita, title="New chat")
    return conversation.messages.create(role="user", content="Key rotation?")


def use_transport(monkeypatch, transport: httpx.AsyncBaseTransport) -> None:
    monkeypatch.setattr(
        ai_stream,
        "make_client",
        lambda: httpx.AsyncClient(
            transport=transport,
            base_url="http://ai",
            headers={"X-Service-Token": "dev-service-token"},
        ),
    )


async def read_stream(async_client, user, message_id: int) -> str:
    await async_client.aforce_login(user)
    response = await async_client.get(f"/chat/messages/{message_id}/stream/")
    if response.status_code != 200:
        return str(response.status_code)
    return "".join([c.decode() async for c in response.streaming_content])


async def test_streams_tokens_then_saves_answer(
    async_client, sita, question, monkeypatch
):
    monkeypatch.setenv("STUB_TOKEN_DELAY", "0")
    use_transport(monkeypatch, httpx.ASGITransport(app=ai_app))
    body = await read_stream(async_client, sita, question.pk)
    assert body.startswith("event: token\n")
    assert body.count("event: done") == 1
    assert await Message.objects.filter(role="assistant").acount() == 1


async def test_other_users_cannot_stream(async_client, question):
    mallory = await User.objects.acreate_user("mallory", password="pw")
    assert await read_stream(async_client, mallory, question.pk) == "404"


async def test_ai_outage_renders_failure(async_client, sita, question, monkeypatch):
    def refuse(request):
        raise httpx.ConnectError("connection refused")

    use_transport(monkeypatch, httpx.MockTransport(refuse))
    body = await read_stream(async_client, sita, question.pk)
    assert "could not answer" in body
    assert await Message.objects.filter(role="assistant").acount() == 0
