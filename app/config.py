from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    APP_HOST: str = "0.0.0.0"
    APP_PORT: int = 8000
    API_KEY: str = "changeme"

    WEATHER_LAT: float = -23.5505
    WEATHER_LON: float = -46.6333
    WEATHER_TIMEZONE: str = "America/Sao_Paulo"

    GOOGLE_CREDENTIALS_FILE: str = "credentials/google_credentials.json"
    GOOGLE_TOKEN_FILE: str = "credentials/token.json"
    GOOGLE_CALENDAR_ID: str = "primary"

    WHATSAPP_BRIDGE_URL: str = "http://localhost:3001"
    WHATSAPP_BRIDGE_SECRET: str = "changeme"

    OPENAI_API_KEY: str = ""
    WHISPER_USE_LOCAL: bool = False
    WHISPER_LOCAL_MODEL: str = "base"

    DATABASE_URL: str = "sqlite+aiosqlite:///./data/notes.db"

    WEATHER_CACHE_TTL: int = 900
    CURRENCY_CACHE_TTL: int = 1800
    CALENDAR_CACHE_TTL: int = 300
    GMAIL_CACHE_TTL: int = 300
    WHATSAPP_CACHE_TTL: int = 300


settings = Settings()
