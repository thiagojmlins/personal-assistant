import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_missing_auth_header(client: AsyncClient):
    r = await client.get("/weather")
    assert r.status_code == 422  # Missing required header


@pytest.mark.asyncio
async def test_wrong_api_key(client: AsyncClient):
    r = await client.get("/weather", headers={"Authorization": "Bearer wrong-key"})
    assert r.status_code == 401


@pytest.mark.asyncio
async def test_valid_api_key_passes_auth(client: AsyncClient):
    # weather may fail with 502 (external service) but not 401
    r = await client.get("/weather", headers={"Authorization": "Bearer test-key"})
    assert r.status_code != 401
