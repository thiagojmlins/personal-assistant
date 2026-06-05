import pytest
import respx
import httpx
from httpx import AsyncClient
from tests.conftest import AUTH
from app.cache import whatsapp_cache
from app.config import settings


MOCK_MESSAGES = {
    "messages": [
        {"from": "Alice", "body": "Are you free at 3pm?", "date": "2026-06-05 09:12"},
        {"from": "Bob", "body": "Check the report", "date": "2026-06-05 08:00"},
    ]
}


@pytest.mark.asyncio
@respx.mock
async def test_whatsapp_endpoint(client: AsyncClient):
    whatsapp_cache.clear()
    respx.get(f"{settings.WHATSAPP_BRIDGE_URL}/messages").mock(
        return_value=httpx.Response(200, json=MOCK_MESSAGES)
    )
    r = await client.get("/whatsapp/recent", headers=AUTH)
    assert r.status_code == 200
    body = r.json()
    assert len(body["messages"]) == 2
    assert body["messages"][0]["sender"] == "Alice"
    assert body["messages"][0]["preview"] == "Are you free at 3pm?"


@pytest.mark.asyncio
@respx.mock
async def test_whatsapp_bridge_down_returns_empty(client: AsyncClient):
    whatsapp_cache.clear()
    respx.get(f"{settings.WHATSAPP_BRIDGE_URL}/messages").mock(
        side_effect=httpx.ConnectError("Connection refused")
    )
    r = await client.get("/whatsapp/recent", headers=AUTH)
    assert r.status_code == 200
    assert r.json()["messages"] == []
