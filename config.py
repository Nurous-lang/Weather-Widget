API_PROVIDER = "open-meteo"
LATITUDE = 52.52
LONGITUDE = 13.405
UPDATE_INTERVAL_SECONDS = 900
TIMEZONE = "Europe/Berlin"
DEFAULT_CITY = "Berlin"
DEMO_MODE = False
DEFAULT_TOPMOST = True
DEFAULT_WIDGET_WIDTH = 360
DEFAULT_WIDGET_HEIGHT = 240
DEFAULT_REFRESH_SECONDS = 900
DEFAULT_WIDGET_OPACITY = 0.97
DEFAULT_SHOW_HINTS = True
DEFAULT_COMPACT_MODE = False
DEFAULT_ICON_ANIMATION = True
DEFAULT_SHOW_RAIN_AMOUNT = True
DEFAULT_SHOW_PROGNOSIS = True
DEFAULT_FORECAST_SLOTS = 4
DEFAULT_AUTO_DETECT_LOCATION = True
ICON_TYPES = ["sunny", "cloudy", "rain", "snow", "storm"]
CITY_COORDINATES = {
    "berlin": (52.52, 13.405, "Europe/Berlin"),
    "london": (51.5074, -0.1278, "Europe/London"),
    "paris": (48.8566, 2.3522, "Europe/Paris"),
    "new york": (40.7128, -74.0060, "America/New_York"),
    "tokyo": (35.6895, 139.6917, "Asia/Tokyo"),
    "sydney": (-33.8688, 151.2093, "Australia/Sydney"),
    "los angeles": (34.0522, -118.2437, "America/Los_Angeles"),
    "moscow": (55.7558, 37.6173, "Europe/Moscow"),
}
SETTINGS_FILE = "launcher_settings.json"

DWD_REGION_BOUNDS = {
    "min_lat": 46.0,
    "max_lat": 56.5,
    "min_lon": 4.0,
    "max_lon": 16.5,
}
DEFAULT_WEATHER_PROVIDER = "Open-Meteo"
DWD_WEATHER_PROVIDER = "DWD"

THEMES = {
    "Dark": {
        "bg": "#10131d",
        "surface": "#171c2d",
        "fg": "#eef2ff",
        "subtext": "#99a4c5",
        "city": "#7ac7ff",
        "accent": "#58b0ff",
        "border": "#2c3450",
    },
    "Light": {
        "bg": "#f4f6fb",
        "surface": "#ffffff",
        "fg": "#1f2937",
        "subtext": "#6b7280",
        "city": "#2563eb",
        "accent": "#0ea5e9",
        "border": "#d1d5db",
    },
    "Glass": {
        "bg": "#0b1120",
        "surface": "#11203a",
        "fg": "#e3f2ff",
        "subtext": "#94a6c4",
        "city": "#7ee0ff",
        "accent": "#6be2ff",
        "border": "#203050",
    },
    "Solarized": {
        "bg": "#002b36",
        "surface": "#073642",
        "fg": "#fdf6e3",
        "subtext": "#93a1a1",
        "city": "#b58900",
        "accent": "#2aa198",
        "border": "#586e75",
    },
}
