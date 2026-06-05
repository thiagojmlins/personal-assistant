from pydantic import BaseModel


class CurrentWeather(BaseModel):
    temp_c: float
    condition: str
    humidity: int
    wind_kmh: float


class DailyForecast(BaseModel):
    temp_max: float
    temp_min: float
    condition: str


class WeatherResponse(BaseModel):
    current: CurrentWeather
    tomorrow: DailyForecast
