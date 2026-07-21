import argparse
import tkinter as tk

from config import THEMES
from ui.widget import WeatherWidget


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Run the weather widget")
    parser.add_argument("--demo", action="store_true", help="Use demo weather data instead of the live API")
    parser.add_argument("--city", default=None, help="Override the city label shown in the widget")
    parser.add_argument("--lat", type=float, default=None, help="Latitude for the weather location")
    parser.add_argument("--lon", type=float, default=None, help="Longitude for the weather location")
    parser.add_argument("--tz", default=None, help="Timezone for the weather API request")
    parser.add_argument("--x", type=int, default=20, help="Widget window X position")
    parser.add_argument("--y", type=int, default=20, help="Widget window Y position")
    parser.add_argument("--width", type=int, default=None, help="Widget window width")
    parser.add_argument("--height", type=int, default=None, help="Widget window height")
    parser.add_argument("--theme", choices=list(THEMES.keys()), default="Dark", help="Widget color theme")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    root = tk.Tk()
    root.title("Weather Widget")
    WeatherWidget(
        root,
        demo_mode=args.demo,
        city=args.city,
        latitude=args.lat,
        longitude=args.lon,
        timezone=args.tz,
        x=args.x,
        y=args.y,
        width=args.width,
        height=args.height,
        theme=args.theme,
    )
    root.mainloop()


if __name__ == "__main__":
    main()
