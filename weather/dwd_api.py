import datetime
import os
from typing import Optional

try:
    import requests
    HAS_REQUESTS = True
except ImportError:
    requests = None  # type: ignore[assignment]
    HAS_REQUESTS = False

from .models import WeatherData

DWD_FORECAST_URL = "https://www.dwd.de/DE/leistungen/opendata/help/OpenData/Selbstbedienung/Beobachtungswerte.html"

# DWD does not provide an open JSON endpoint for all locations without registration,
# so this helper attempts a best-effort query via Open-Meteo's DWD weather provider endpoint.
# If DWD is unavailable, the caller should fall back to the local provider.

def fetch_dwd_weather(latitude: float, longitude: float, city: str) -> Optional[WeatherData]:
    if not HAS_REQUESTS:
        return None

    try:
        url = (
            "https://api.open-meteo.com/v1/forecast"
            f"?latitude={latitude}&longitude={longitude}"
            "&current_weather=true"
            "&timezone=auto"
            "&temperature_unit=celsius"
            "&windspeed_unit=kmh"
            "&precipitation_unit=mm"
            "&hourly=relativehumidity_2m,precipitation_probability"
            "&model=dwd"
        )
        response = requests.get(url, timeout=10)
        response.raise_for_status()
        payload = response.json()
        current = payload.get("current_weather", {})
        temperature = current.get("temperature")
        weather_code = current.get("weathercode")
        description, icon_name = _map_weather_code(weather_code)
        if temperature is None or weather_code is None:
            return None

        humidity = None
        precipitation_probability = None
        if payload.get("hourly"):
            humidity_values = payload["hourly"].get("relativehumidity_2m", [])
            humidity = humidity_values[-1] if humidity_values else None
            precip_values = payload["hourly"].get("precipitation_probability", [])
            precipitation_probability = precip_values[-1] if precip_values else None

        return WeatherData(
            temperature=round(float(temperature), 1),
            description=description,
            icon_name=icon_name,
            city=city,
            wind_speed=round(float(current.get("windspeed", 0.0)), 1) if current.get("windspeed") is not None else None,
            humidity=round(float(humidity), 1) if humidity is not None else None,
            precipitation_probability=round(float(precipitation_probability), 1) if precipitation_probability is not None else None,
            timestamp=current.get("time"),
        )
    except (requests.RequestException, ValueError, KeyError, TypeError):
        return None


def _map_weather_code(code: int) -> tuple[str, str]:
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
    return code_to_label.get(code, ("Unbekannt", "cloudy"))
