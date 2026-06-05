import asyncio
import logging
from datetime import datetime, timezone

from fastapi import APIRouter, Depends
from app.dependencies import require_api_key
from app.services.weather_service import get_weather
from app.services.currency_service import get_currency
from app.services.calendar_service import get_calendar
from app.services.gmail_service import get_gmail
from app.services.whatsapp_service import get_whatsapp

router = APIRouter(prefix="/dashboard", tags=["dashboard"], dependencies=[Depends(require_api_key)])

logger = logging.getLogger(__name__)


async def _safe(coro, default):
    try:
        return await coro
    except Exception as exc:
        logger.warning("Dashboard partial failure: %s", exc)
        return default


@router.get("")
async def dashboard() -> dict:
    weather, currency, calendar, gmail, whatsapp = await asyncio.gather(
        _safe(get_weather(), None),
        _safe(get_currency(), None),
        _safe(get_calendar(), None),
        _safe(get_gmail(), None),
        _safe(get_whatsapp(), None),
    )

    next_event = None
    if calendar and calendar.events:
        e = calendar.events[0]
        next_event = {"title": e.title, "start": e.start, "date": e.date}

    latest_wa = None
    if whatsapp and whatsapp.messages:
        m = whatsapp.messages[0]
        latest_wa = {"from": m.sender, "preview": m.preview}

    emails = []
    if gmail:
        emails = [{"from": e.sender, "subject": e.subject} for e in gmail.emails]

    return {
        "weather": (
            {
                "temp_c": weather.current.temp_c,
                "condition": weather.current.condition,
                "humidity": weather.current.humidity,
                "tomorrow_max": weather.tomorrow.temp_max,
                "tomorrow_min": weather.tomorrow.temp_min,
                "tomorrow_condition": weather.tomorrow.condition,
            }
            if weather
            else None
        ),
        "next_event": next_event,
        "emails": emails,
        "currency": (
            {"USD_BRL": currency.USD_BRL, "EUR_BRL": currency.EUR_BRL} if currency else None
        ),
        "latest_wa": latest_wa,
        "refreshed_at": datetime.now(timezone.utc).isoformat(),
    }
