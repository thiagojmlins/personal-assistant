from datetime import datetime
from pydantic import BaseModel


class NoteRead(BaseModel):
    model_config = {"from_attributes": True}

    id: int
    transcript: str
    original_filename: str
    duration_seconds: float | None
    created_at: datetime


class NoteList(BaseModel):
    notes: list[NoteRead]
    total: int
