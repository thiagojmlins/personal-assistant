from fastapi import APIRouter, Depends, HTTPException
from app.dependencies import require_api_key
from app.schemas.calendar import CalendarResponse
from app.services.calendar_service import get_calendar

router = APIRouter(prefix="/calendar", tags=["calendar"], dependencies=[Depends(require_api_key)])


@router.get("/upcoming", response_model=CalendarResponse)
async def upcoming_events() -> CalendarResponse:
    try:
        return await get_calendar()
    except RuntimeError as exc:
        raise HTTPException(status_code=503, detail=str(exc))
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"Calendar service error: {exc}")
