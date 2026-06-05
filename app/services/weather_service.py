import httpx
from app.config import settings
from app.schemas.weather import WeatherResponse, CurrentWeather, DailyForecast
from app.cache import weather_cache, cached

# WMO weather interpretation codes → human-readable strings
WMO_CODES: dict[int, str] = {
    0: "Clear sky", 1: "Mainly clear", 2: "Partly cloudy", 3: "Overcast",
    45: "Fog", 48: "Fog", 51: "Light drizzle", 53: "Drizzle", 55: "Heavy drizzle",
    61: "Light rain", 63: "Rain", 65: "Heavy rain",
    71: "Light snow", 73: "Snow", 75: "Heavy snow",
    80: "Rain showers", 81: "Rain showers", 82: "Heavy showers",
    85: "Snow showers", 86: "Heavy snow showers",
    95: "Thunderstorm", 96: "Thunderstorm", 99: "Thunderstorm",
}

_OPEN_METEO_URL = "https://api.open-meteo.com/v1/forecast"


def _wmo(code: int) -> str:
    return WMO_CODES.get(code, "Unknown")


async def _fetch_weather() -> WeatherResponse:
    params = {
        "latitude": settings.WEATHER_LAT,
        "longitude": settings.WEATHER_LON,
        "timezone": settings.WEATHER_TIMEZONE,
        "forecast_days": 2,
        "current": "temperature_2m,relative_humidity_2m,wind_speed_10m,weather_code",
        "daily": "weather_code,temperature_2m_max,temperature_2m_min",
    }
    async with httpx.AsyncClient(timeout=10) as client:
        r = await client.get(_OPEN_METEO_URL, params=params)
        r.raise_for_status()
        data = r.json()

    current = data["current"]
    daily = data["daily"]

    return WeatherResponse(
        current=CurrentWeather(
            temp_c=round(current["temperature_2m"], 1),
            condition=_wmo(current["weather_code"]),
            humidity=int(current["relative_humidity_2m"]),
            wind_kmh=round(current["wind_speed_10m"], 1),
        ),
        tomorrow=DailyForecast(
            temp_max=round(daily["temperature_2m_max"][1], 1),
            temp_min=round(daily["temperature_2m_min"][1], 1),
            condition=_wmo(daily["weather_code"][1]),
        ),
    )


async def get_weather() -> WeatherResponse:
    return await cached(weather_cache, _fetch_weather)
