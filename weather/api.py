import os
from typing import Any, Dict, Optional

try:
    import requests
    HAS_REQUESTS = True
except ImportError:
    requests = None  # type: ignore[assignment]
    HAS_REQUESTS = False

from config import (
    DEFAULT_CITY,
    DWD_REGION_BOUNDS,
    DWD_WEATHER_PROVIDER,
    DEFAULT_WEATHER_PROVIDER,
    LATITUDE,
    LONGITUDE,
    TIMEZONE,
)
from .dwd_api import fetch_dwd_weather
from .models import WeatherData


def _is_in_dwd_region(latitude: float, longitude: float) -> bool:
    """Check if the location is in or near Germany so we can prefer DWD data."""
    return (
        DWD_REGION_BOUNDS["min_lat"] <= latitude <= DWD_REGION_BOUNDS["max_lat"]
        and DWD_REGION_BOUNDS["min_lon"] <= longitude <= DWD_REGION_BOUNDS["max_lon"]
    )


def _get_latest_humidity(payload: Dict[str, Any]) -> Optional[float]:
    if not payload.get("hourly"):
        return None
    humidity_values = payload["hourly"].get("relativehumidity_2m", [])
    if not humidity_values:
        return None
    return round(float(humidity_values[-1]), 1)


def _get_latest_precipitation_probability(payload: Dict[str, Any]) -> Optional[float]:
    if not payload.get("hourly"):
        return None
    precip_values = payload["hourly"].get("precipitation_probability", [])
    if not precip_values:
        return None
    return round(float(precip_values[-1]), 1)


def _get_latest_precipitation_amount(payload: Dict[str, Any]) -> Optional[float]:
    if not payload.get("hourly"):
        return None
    precip_values = payload["hourly"].get("precipitation", [])
    if not precip_values:
        return None
    return round(float(precip_values[-1]), 1)


def _get_hourly_forecast(payload: Dict[str, Any], limit: int = 4) -> Optional[list[dict]]:
    hourly = payload.get("hourly") or {}
    times = hourly.get("time", []) or []
    temperatures = hourly.get("temperature_2m", []) or []
    precipitation = hourly.get("precipitation_probability", []) or []
    if not times:
        return None
    slots = []
    for index in range(min(limit, len(times))):
        timestamp = times[index]
        slots.append(
            {
                "time": timestamp,
                "temperature": round(float(temperatures[index]), 1) if index < len(temperatures) else None,
                "precipitation": round(float(precipitation[index]), 1) if index < len(precipitation) else None,
            }
        )
    return slots


def _get_current_payload(payload: Dict[str, Any]) -> Dict[str, Any]:
    current_weather = payload.get("current_weather")
    if isinstance(current_weather, dict):
        return current_weather
    current = payload.get("current")
    if isinstance(current, dict):
        return current
    return {}


def _get_current_value(payload: Dict[str, Any], *keys: str) -> Any:
    current = _get_current_payload(payload)
    for key in keys:
        if current.get(key) is not None:
            return current.get(key)
    for key in keys:
        if payload.get(key) is not None:
            return payload.get(key)
    return None


def parse_weather_payload(payload: Dict[str, Any], city: str = DEFAULT_CITY) -> WeatherData:
    """Normalize the Open-Meteo JSON response to our internal WeatherData model."""
    current = _get_current_payload(payload)
    weather_code = _get_current_value(payload, "weathercode", "weather_code")
    temperature = _get_current_value(payload, "temperature", "temperature_2m")
    wind_speed = _get_current_value(payload, "windspeed", "windspeed_10m")
    humidity = _get_latest_humidity(payload)
    precipitation_probability = _get_latest_precipitation_probability(payload)
    precipitation_amount = _get_latest_precipitation_amount(payload)
    hourly_forecast = _get_hourly_forecast(payload, limit=4)
    timestamp = current.get("time") or payload.get("time")

    if temperature is None:
        temperature = 0.0
    if weather_code is None:
        weather_code = 0

    code_to_label = {
        0: ("Klarer Himmel", "sunny"),
        1: ("Meist klar", "sunny"),
        2: ("Teilweise bewölkt", "cloudy"),
        3: ("Bewölkt", "cloudy"),
        45: ("Nebel", "cloudy"),
        48: ("Raureif", "cloudy"),
        51: ("Leichter Niesel", "rain"),
        53: ("Mäßiger Niesel", "rain"),
        55: ("Starker Niesel", "rain"),
        61: ("Leichter Regen", "rain"),
        63: ("Regen", "rain"),
        65: ("Starker Regen", "rain"),
        71: ("Schnee", "snow"),
        73: ("Starker Schnee", "snow"),
        75: ("Schneesturm", "snow"),
        95: ("Gewitter", "storm"),
    }

    description, icon_name = code_to_label.get(weather_code, ("Unbekannt", "cloudy"))
    return WeatherData(
        temperature=round(float(temperature), 1),
        description=description,
        icon_name=icon_name,
        city=city,
        humidity=humidity,
        wind_speed=round(float(wind_speed), 1) if wind_speed is not None else None,
        precipitation_probability=precipitation_probability,
        precipitation_amount=precipitation_amount,
        provider=DEFAULT_WEATHER_PROVIDER,
        timestamp=timestamp,
        hourly_forecast=hourly_forecast,
    )


def build_demo_weather_data(city: str = DEFAULT_CITY) -> WeatherData:
    demo_samples = [
        (21.3, "Klarer Himmel", "sunny", 44.0, 10.5),
        (16.8, "Bewölkt", "cloudy", 58.0, 8.6),
        (12.1, "Leichter Regen", "rain", 71.0, 12.2),
        (0.4, "Schnee", "snow", 86.0, 6.1),
        (24.7, "Gewitter", "storm", 65.0, 20.8),
    ]
    index = len(city) % len(demo_samples)
    temperature, description, icon_name, humidity, wind_speed = demo_samples[index]
    return WeatherData(
        temperature=temperature,
        description=description,
        icon_name=icon_name,
        city=city,
        humidity=humidity,
        wind_speed=wind_speed,
        precipitation_probability=20.0,
        precipitation_amount=1.2,
        provider="Demo",
        timestamp="N/A",
        hourly_forecast=[
            {"time": "Now", "temperature": 21.3, "precipitation": 10},
            {"time": "+30m", "temperature": 20.8, "precipitation": 15},
            {"time": "+60m", "temperature": 20.1, "precipitation": 25},
            {"time": "+90m", "temperature": 19.7, "precipitation": 30},
        ],
    )


def fetch_weather(
    city: str = DEFAULT_CITY,
    latitude: float = LATITUDE,
    longitude: float = LONGITUDE,
    timezone: str = TIMEZONE,
    demo_mode: bool = False,
) -> WeatherData:
    if demo_mode or os.getenv("WEATHER_WIDGET_DEMO_MODE", "0").lower() in {"1", "true", "yes", "on"}:
        return build_demo_weather_data(city)

    if not HAS_REQUESTS:
        return build_demo_weather_data(city)

    # Prefer DWD weather for locations inside or near Germany.
    # If DWD is unavailable, fall back to Open-Meteo's global provider.
    if _is_in_dwd_region(latitude, longitude):
        dwd_data = fetch_dwd_weather(latitude, longitude, city)
        if dwd_data is not None:
            dwd_data.provider = DWD_WEATHER_PROVIDER
            return dwd_data

    try:
        url = (
            "https://api.open-meteo.com/v1/forecast"
            f"?latitude={latitude}&longitude={longitude}&current_weather=true&timezone={timezone}"
            "&temperature_unit=celsius&windspeed_unit=kmh&precipitation_unit=mm"
            "&hourly=temperature_2m,relativehumidity_2m,precipitation_probability,precipitation"
        )
        response = requests.get(url, timeout=10)
        response.raise_for_status()
        data = response.json()
        weather_data = parse_weather_payload(data, city=city)
        weather_data.provider = DEFAULT_WEATHER_PROVIDER
        return weather_data
    except (requests.RequestException, ValueError, KeyError, TypeError):
        return build_demo_weather_data(city)
