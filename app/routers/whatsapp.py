from fastapi import APIRouter, Depends, HTTPException
from app.dependencies import require_api_key
from app.schemas.whatsapp import WhatsAppResponse
from app.services.whatsapp_service import get_whatsapp

router = APIRouter(prefix="/whatsapp", tags=["whatsapp"], dependencies=[Depends(require_api_key)])


@router.get("/recent", response_model=WhatsAppResponse)
async def recent_messages() -> WhatsAppResponse:
    try:
        return await get_whatsapp()
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"WhatsApp service error: {exc}")
