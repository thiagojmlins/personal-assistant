import logging
from contextlib import asynccontextmanager

import httpx
from fastapi import FastAPI

from app.db.database import create_tables
from app.config import settings
from app.routers import health, weather, calendar, gmail, whatsapp, currency, notes, dashboard

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("Starting personal-assistant API")
    await create_tables()

    try:
        async with httpx.AsyncClient(timeout=3) as client:
            r = await client.get(f"{settings.WHATSAPP_BRIDGE_URL}/health")
            r.raise_for_status()
            logger.info("WhatsApp bridge: connected")
    except Exception:
        logger.warning("WhatsApp bridge not reachable — /whatsapp endpoint will return empty")

    yield

    logger.info("Shutting down personal-assistant API")


app = FastAPI(
    title="Personal Assistant API",
    description="ESP32 e-Paper personal assistant backend",
    version="0.1.0",
    lifespan=lifespan,
)

app.include_router(health.router)
app.include_router(dashboard.router)
app.include_router(weather.router)
app.include_router(calendar.router)
app.include_router(gmail.router)
app.include_router(whatsapp.router)
app.include_router(currency.router)
app.include_router(notes.router)
