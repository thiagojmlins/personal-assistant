from pydantic import BaseModel


class CalendarEvent(BaseModel):
    title: str
    start: str
    date: str


class CalendarResponse(BaseModel):
    events: list[CalendarEvent]
