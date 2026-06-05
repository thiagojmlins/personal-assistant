import pytest
import respx
import httpx
from httpx import AsyncClient
from tests.conftest import AUTH
from app.cache import weather_cache


MOCK_OPEN_METEO = {
    "current": {
        "temperature_2m": 22.5,
        "relative_humidity_2m": 65,
        "wind_speed_10m": 12.3,
        "weather_code": 2,
    },
    "daily": {
        "weather_code": [2, 61],
        "temperature_2m_max": [25.0, 23.0],
        "temperature_2m_min": [15.0, 14.0],
    },
}


@pytest.mark.asyncio
@respx.mock
async def test_weather_endpoint(client: AsyncClient):
    weather_cache.clear()
    respx.get("https://api.open-meteo.com/v1/forecast").mock(
        return_value=httpx.Response(200, json=MOCK_OPEN_METEO)
    )
    r = await client.get("/weather", headers=AUTH)
    assert r.status_code == 200
    body = r.json()
    assert body["current"]["temp_c"] == 22.5
    assert body["current"]["condition"] == "Partly cloudy"
    assert body["current"]["humidity"] == 65
    assert body["tomorrow"]["temp_max"] == 23.0
    assert body["tomorrow"]["condition"] == "Light rain"


@pytest.mark.asyncio
@respx.mock
async def test_weather_cache_hit(client: AsyncClient):
    weather_cache.clear()
    route = respx.get("https://api.open-meteo.com/v1/forecast").mock(
        return_value=httpx.Response(200, json=MOCK_OPEN_METEO)
    )
    await client.get("/weather", headers=AUTH)
    await client.get("/weather", headers=AUTH)
    # Cache hit: HTTP call should only fire once
    assert route.call_count == 1


@pytest.mark.asyncio
@respx.mock
async def test_weather_upstream_error(client: AsyncClient):
    weather_cache.clear()
    respx.get("https://api.open-meteo.com/v1/forecast").mock(
        return_value=httpx.Response(500)
    )
    r = await client.get("/weather", headers=AUTH)
    assert r.status_code == 502
