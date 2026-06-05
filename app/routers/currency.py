from fastapi import APIRouter, Depends, HTTPException
from app.dependencies import require_api_key
from app.schemas.currency import CurrencyResponse
from app.services.currency_service import get_currency

router = APIRouter(prefix="/currency", tags=["currency"], dependencies=[Depends(require_api_key)])


@router.get("", response_model=CurrencyResponse)
async def currency_rates() -> CurrencyResponse:
    try:
        return await get_currency()
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"Currency service error: {exc}")
