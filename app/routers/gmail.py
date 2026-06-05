from fastapi import APIRouter, Depends, HTTPException
from app.dependencies import require_api_key
from app.schemas.gmail import GmailResponse
from app.services.gmail_service import get_gmail

router = APIRouter(prefix="/gmail", tags=["gmail"], dependencies=[Depends(require_api_key)])


@router.get("/recent", response_model=GmailResponse)
async def recent_emails() -> GmailResponse:
    try:
        return await get_gmail()
    except RuntimeError as exc:
        raise HTTPException(status_code=503, detail=str(exc))
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"Gmail service error: {exc}")
