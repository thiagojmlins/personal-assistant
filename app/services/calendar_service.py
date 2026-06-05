import logging
import os
from datetime import datetime, timezone, date

from google.oauth2.credentials import Credentials
from google.auth.transport.requests import Request
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build

from app.config import settings
from app.schemas.calendar import CalendarResponse, CalendarEvent
from app.cache import calendar_cache, cached

logger = logging.getLogger(__name__)

SCOPES = [
    "https://www.googleapis.com/auth/calendar.readonly",
    "https://www.googleapis.com/auth/gmail.readonly",
]


def _get_google_creds() -> Credentials:
    creds = None
    if os.path.exists(settings.GOOGLE_TOKEN_FILE):
        creds = Credentials.from_authorized_user_file(settings.GOOGLE_TOKEN_FILE, SCOPES)

    if creds and creds.valid:
        return creds

    if creds and creds.expired and creds.refresh_token:
        creds.refresh(Request())
        _save_token(creds)
        return creds

    raise RuntimeError(
        f"Google credentials not found or expired. "
        f"Run scripts/setup_google_auth.py to authenticate. "
        f"Token file: {settings.GOOGLE_TOKEN_FILE}"
    )


def _save_token(creds: Credentials) -> None:
    os.makedirs(os.path.dirname(settings.GOOGLE_TOKEN_FILE), exist_ok=True)
    with open(settings.GOOGLE_TOKEN_FILE, "w") as f:
        f.write(creds.to_json())


def _label_date(dt_str: str) -> str:
    today = date.today()
    try:
        event_date = datetime.fromisoformat(dt_str.replace("Z", "+00:00")).date()
        if event_date == today:
            return "Today"
        delta = (event_date - today).days
        if delta == 1:
            return "Tomorrow"
        return event_date.strftime("%b %d")
    except Exception:
        return dt_str


async def _fetch_calendar() -> CalendarResponse:
    creds = _get_google_creds()
    service = build("calendar", "v3", credentials=creds, cache_discovery=False)

    now = datetime.now(timezone.utc).isoformat()
    result = (
        service.events()
        .list(
            calendarId=settings.GOOGLE_CALENDAR_ID,
            timeMin=now,
            maxResults=5,
            singleEvents=True,
            orderBy="startTime",
        )
        .execute()
    )

    events: list[CalendarEvent] = []
    for item in result.get("items", []):
        start = item["start"].get("dateTime", item["start"].get("date", ""))
        try:
            dt = datetime.fromisoformat(start.replace("Z", "+00:00"))
            time_str = dt.strftime("%H:%M")
        except Exception:
            time_str = start

        events.append(
            CalendarEvent(
                title=item.get("summary", "No title")[:30],
                start=time_str,
                date=_label_date(start),
            )
        )

    return CalendarResponse(events=events)


async def get_calendar() -> CalendarResponse:
    return await cached(calendar_cache, _fetch_calendar)


def get_google_creds_for_auth() -> Credentials:
    return _get_google_creds()
