from dataclasses import dataclass
from typing import Optional


@dataclass
class WeatherData:
    temperature: float
    description: str
    icon_name: str
    city: str
    humidity: Optional[float] = None
    wind_speed: Optional[float] = None
    precipitation_probability: Optional[float] = None
    precipitation_amount: Optional[float] = None
    provider: Optional[str] = None
    timestamp: Optional[str] = None
    hourly_forecast: Optional[list[dict]] = None
