import asyncio
from typing import Any, Callable, Coroutine
from cachetools import TTLCache
from app.config import settings

weather_cache: TTLCache = TTLCache(maxsize=1, ttl=settings.WEATHER_CACHE_TTL)
currency_cache: TTLCache = TTLCache(maxsize=1, ttl=settings.CURRENCY_CACHE_TTL)
calendar_cache: TTLCache = TTLCache(maxsize=1, ttl=settings.CALENDAR_CACHE_TTL)
gmail_cache: TTLCache = TTLCache(maxsize=1, ttl=settings.GMAIL_CACHE_TTL)
whatsapp_cache: TTLCache = TTLCache(maxsize=1, ttl=settings.WHATSAPP_CACHE_TTL)

_CACHE_KEY = "data"


async def cached(cache: TTLCache, fn: Callable[[], Coroutine[Any, Any, Any]]) -> Any:
    if _CACHE_KEY in cache:
        return cache[_CACHE_KEY]
    result = await fn()
    cache[_CACHE_KEY] = result
    return result
