import json
import pytest
import respx
import httpx
from httpx import AsyncClient
from unittest.mock import AsyncMock, patch
from tests.conftest import AUTH
from app.cache import weather_cache, currency_cache, calendar_cache, gmail_cache, whatsapp_cache
from app.config import settings


MOCK_WEATHER = {
    "current": {
        "temperature_2m": 20.0,
        "relative_humidity_2m": 70,
        "wind_speed_10m": 10.0,
        "weather_code": 0,
    },
    "daily": {
        "weather_code": [0, 1],
        "temperature_2m_max": [24.0, 22.0],
        "temperature_2m_min": [16.0, 15.0],
    },
}

MOCK_CURRENCY = {
    "USDBRL": {"bid": "5.2400"},
    "EURBRL": {"bid": "5.7100"},
}

MOCK_GOOGLE_EVENTS = {"items": []}
MOCK_GMAIL_LIST = {"messages": []}
MOCK_WA = {"messages": []}


@pytest.mark.asyncio
@respx.mock
async def test_dashboard_returns_all_keys(client: AsyncClient):
    weather_cache.clear()
    currency_cache.clear()
    calendar_cache.clear()
    gmail_cache.clear()
    whatsapp_cache.clear()

    respx.get("https://api.open-meteo.com/v1/forecast").mock(
        return_value=httpx.Response(200, json=MOCK_WEATHER)
    )
    respx.get("https://economia.awesomeapi.com.br/json/last/USD-BRL,EUR-BRL").mock(
        return_value=httpx.Response(200, json=MOCK_CURRENCY)
    )
    respx.get(f"{settings.WHATSAPP_BRIDGE_URL}/messages").mock(
        return_value=httpx.Response(200, json=MOCK_WA)
    )

    with (
        patch("app.services.calendar_service._get_google_creds"),
        patch(
            "app.services.calendar_service._fetch_calendar",
            new=AsyncMock(return_value=__import__("app.schemas.calendar", fromlist=["CalendarResponse"]).CalendarResponse(events=[])),
        ),
        patch(
            "app.services.gmail_service._fetch_gmail",
            new=AsyncMock(return_value=__import__("app.schemas.gmail", fromlist=["GmailResponse"]).GmailResponse(emails=[])),
        ),
    ):
        r = await client.get("/dashboard", headers=AUTH)

    assert r.status_code == 200
    body = r.json()
    assert "weather" in body
    assert "currency" in body
    assert "next_event" in body
    assert "emails" in body
    assert "latest_wa" in body
    assert "refreshed_at" in body


@pytest.mark.asyncio
@respx.mock
async def test_dashboard_payload_size(client: AsyncClient):
    """Dashboard JSON must stay under 1024 bytes to be ESP32-friendly."""
    weather_cache.clear()
    currency_cache.clear()
    calendar_cache.clear()
    gmail_cache.clear()
    whatsapp_cache.clear()

    respx.get("https://api.open-meteo.com/v1/forecast").mock(
        return_value=httpx.Response(200, json=MOCK_WEATHER)
    )
    respx.get("https://economia.awesomeapi.com.br/json/last/USD-BRL,EUR-BRL").mock(
        return_value=httpx.Response(200, json=MOCK_CURRENCY)
    )
    respx.get(f"{settings.WHATSAPP_BRIDGE_URL}/messages").mock(
        return_value=httpx.Response(200, json=MOCK_WA)
    )

    with (
        patch(
            "app.services.calendar_service._fetch_calendar",
            new=AsyncMock(return_value=__import__("app.schemas.calendar", fromlist=["CalendarResponse"]).CalendarResponse(events=[])),
        ),
        patch(
            "app.services.gmail_service._fetch_gmail",
            new=AsyncMock(return_value=__import__("app.schemas.gmail", fromlist=["GmailResponse"]).GmailResponse(emails=[])),
        ),
    ):
        r = await client.get("/dashboard", headers=AUTH)

    payload_bytes = len(r.content)
    assert payload_bytes < 1024, f"Dashboard payload too large: {payload_bytes} bytes"
