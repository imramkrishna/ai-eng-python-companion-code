import asyncio

from fastmcp import Client

from pulse.mcp_server import mcp


def call(name: str, args: dict):
    async def go():
        async with Client(mcp) as client:
            return await client.call_tool(name, args, raise_on_error=False)

    return asyncio.run(go())


def test_daily_stats_is_structured() -> None:
    result = call("get_daily_stats", {"city": "Pokhara", "day": "2025-07-01"})
    assert not result.is_error
    assert result.structured_content["city"] == "pokhara"
    assert result.structured_content["rain_mm"] >= 0


def test_unknown_city_is_a_tool_error_not_a_crash() -> None:
    result = call("get_daily_stats", {"city": "Lalitpur", "day": "2025-07-01"})
    assert result.is_error
    assert "Known cities" in result.content[0].text


def test_aqi_boundaries() -> None:
    assert call("aqi_category", {"pm25": 9.0}).data == "Good"
    assert call("aqi_category", {"pm25": 9.1}).data == "Moderate"
