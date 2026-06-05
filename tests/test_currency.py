import pytest
import respx
import httpx
from httpx import AsyncClient
from tests.conftest import AUTH
from app.cache import currency_cache


MOCK_AWESOME = {
    "USDBRL": {"bid": "5.2400", "code": "USD", "codein": "BRL"},
    "EURBRL": {"bid": "5.7100", "code": "EUR", "codein": "BRL"},
}


@pytest.mark.asyncio
@respx.mock
async def test_currency_endpoint(client: AsyncClient):
    currency_cache.clear()
    respx.get("https://economia.awesomeapi.com.br/json/last/USD-BRL,EUR-BRL").mock(
        return_value=httpx.Response(200, json=MOCK_AWESOME)
    )
    r = await client.get("/currency", headers=AUTH)
    assert r.status_code == 200
    body = r.json()
    assert body["USD_BRL"] == 5.24
    assert body["EUR_BRL"] == 5.71
    assert "updated_at" in body


@pytest.mark.asyncio
@respx.mock
async def test_currency_cache_hit(client: AsyncClient):
    currency_cache.clear()
    route = respx.get("https://economia.awesomeapi.com.br/json/last/USD-BRL,EUR-BRL").mock(
        return_value=httpx.Response(200, json=MOCK_AWESOME)
    )
    await client.get("/currency", headers=AUTH)
    await client.get("/currency", headers=AUTH)
    assert route.call_count == 1
