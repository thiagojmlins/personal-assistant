from datetime import datetime, timezone
import httpx
from app.schemas.currency import CurrencyResponse
from app.cache import currency_cache, cached

_AWESOME_API_URL = "https://economia.awesomeapi.com.br/json/last/USD-BRL,EUR-BRL"


async def _fetch_currency() -> CurrencyResponse:
    async with httpx.AsyncClient(timeout=10) as client:
        r = await client.get(_AWESOME_API_URL)
        r.raise_for_status()
        data = r.json()

    return CurrencyResponse(
        USD_BRL=round(float(data["USDBRL"]["bid"]), 4),
        EUR_BRL=round(float(data["EURBRL"]["bid"]), 4),
        updated_at=datetime.now(timezone.utc).isoformat(),
    )


async def get_currency() -> CurrencyResponse:
    return await cached(currency_cache, _fetch_currency)
