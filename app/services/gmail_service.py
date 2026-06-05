import asyncio
import logging
from datetime import datetime

from googleapiclient.discovery import build

from app.schemas.gmail import GmailResponse, EmailSummary
from app.cache import gmail_cache, cached
from app.services.calendar_service import _get_google_creds

logger = logging.getLogger(__name__)

_MAX_EMAILS = 5


def _parse_date(raw: str) -> str:
    try:
        # RFC 2822 date format from Gmail
        from email.utils import parsedate_to_datetime
        dt = parsedate_to_datetime(raw)
        return dt.strftime("%b %d")
    except Exception:
        return raw[:10] if raw else ""


def _get_header(headers: list[dict], name: str) -> str:
    for h in headers:
        if h["name"].lower() == name.lower():
            return h["value"]
    return ""


async def _fetch_gmail() -> GmailResponse:
    creds = _get_google_creds()
    service = build("gmail", "v1", credentials=creds, cache_discovery=False)

    result = service.users().messages().list(
        userId="me",
        labelIds=["INBOX"],
        maxResults=_MAX_EMAILS,
    ).execute()

    message_ids = [m["id"] for m in result.get("messages", [])]

    def fetch_msg(msg_id: str) -> dict:
        return service.users().messages().get(
            userId="me",
            id=msg_id,
            format="metadata",
            metadataHeaders=["From", "Subject", "Date"],
        ).execute()

    loop = asyncio.get_event_loop()
    messages = await asyncio.gather(
        *[loop.run_in_executor(None, fetch_msg, mid) for mid in message_ids]
    )

    emails: list[EmailSummary] = []
    for msg in messages:
        headers = msg.get("payload", {}).get("headers", [])
        raw_from = _get_header(headers, "From")
        sender = raw_from.split("<")[0].strip().strip('"') or raw_from
        emails.append(
            EmailSummary(
                sender=sender[:25],
                subject=_get_header(headers, "Subject")[:35] or "(no subject)",
                date=_parse_date(_get_header(headers, "Date")),
            )
        )

    return GmailResponse(emails=emails)


async def get_gmail() -> GmailResponse:
    return await cached(gmail_cache, _fetch_gmail)
