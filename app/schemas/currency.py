from pydantic import BaseModel


class CurrencyResponse(BaseModel):
    USD_BRL: float
    EUR_BRL: float
    updated_at: str
