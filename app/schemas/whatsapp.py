from pydantic import BaseModel


class WhatsAppMessage(BaseModel):
    sender: str
    preview: str
    date: str


class WhatsAppResponse(BaseModel):
    messages: list[WhatsAppMessage]
