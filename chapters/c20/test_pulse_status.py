import httpx
import pytest

from prototypes import pulse_status


@pytest.fixture
async def client():
    # ASGITransport calls the app in-process; it does not send lifespan events,
    # so seed the cache the way startup would.
    pulse_status.LATEST.update(pulse_status.load_latest(pulse_status.DATA))
    transport = httpx.ASGITransport(app=pulse_status.app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as c:
        yield c


async def test_latest_known_city(client):
    response = await client.get("/v0/cities/pokhara/latest")
    assert response.status_code == 200
    assert response.json()["category"] in {"Good", "Moderate", "Unhealthy"}


async def test_post_is_405_with_allow_header(client):
    response = await client.post("/v0/cities")
    assert response.status_code == 405
    assert response.headers["allow"] == "GET"
