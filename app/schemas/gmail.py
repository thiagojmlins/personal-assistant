from pydantic import BaseModel


class EmailSummary(BaseModel):
    sender: str
    subject: str
    date: str


class GmailResponse(BaseModel):
    emails: list[EmailSummary]
