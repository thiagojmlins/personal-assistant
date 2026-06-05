import logging
import httpx
from app.config import settings
from app.schemas.whatsapp import WhatsAppResponse, WhatsAppMessage
from app.cache import whatsapp_cache, cached

logger = logging.getLogger(__name__)


async def _fetch_whatsapp() -> WhatsAppResponse:
    headers = {"X-Bridge-Secret": settings.WHATSAPP_BRIDGE_SECRET}
    try:
        async with httpx.AsyncClient(timeout=5) as client:
            r = await client.get(
                f"{settings.WHATSAPP_BRIDGE_URL}/messages",
                headers=headers,
                params={"limit": 5},
            )
            r.raise_for_status()
            data = r.json()
    except httpx.HTTPError as exc:
        logger.warning("WhatsApp bridge unavailable: %s", exc)
        return WhatsAppResponse(messages=[])

    messages = [
        WhatsAppMessage(
            sender=m.get("from", "Unknown")[:20],
            preview=m.get("body", "")[:45],
            date=m.get("date", ""),
        )
        for m in data.get("messages", [])
    ]
    return WhatsAppResponse(messages=messages)


async def get_whatsapp() -> WhatsAppResponse:
    return await cached(whatsapp_cache, _fetch_whatsapp)
