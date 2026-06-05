from fastapi import APIRouter, Depends, HTTPException
from app.dependencies import require_api_key
from app.schemas.weather import WeatherResponse
from app.services.weather_service import get_weather

router = APIRouter(prefix="/weather", tags=["weather"], dependencies=[Depends(require_api_key)])


@router.get("", response_model=WeatherResponse)
async def weather() -> WeatherResponse:
    try:
        return await get_weather()
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"Weather service error: {exc}")
