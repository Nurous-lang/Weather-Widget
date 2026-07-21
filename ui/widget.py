import os
import tkinter as tk
from datetime import datetime
from tkinter import font
from typing import Dict, Optional

try:
    from PIL import Image, ImageTk
except ImportError:  # pragma: no cover - optional dependency
    Image = None
    ImageTk = None

from config import (
    DEFAULT_CITY,
    DEFAULT_WIDGET_HEIGHT,
    DEFAULT_WIDGET_WIDTH,
    DEFAULT_ICON_ANIMATION,
    DEFAULT_WIDGET_OPACITY,
    DEFAULT_SHOW_HINTS,
    DEFAULT_COMPACT_MODE,
    DEFAULT_SHOW_RAIN_AMOUNT,
    DEFAULT_SHOW_PROGNOSIS,
    DEFAULT_FORECAST_SLOTS,
    ICON_TYPES,
    THEMES,
    DEFAULT_REFRESH_SECONDS,
)
from weather.api import build_demo_weather_data, fetch_weather


class WeatherWidget:
    def __init__(
        self,
        root: tk.Tk,
        demo_mode: bool = False,
        city: str = None,
        latitude: float = None,
        longitude: float = None,
        timezone: str = None,
        x: int = 20,
        y: int = 20,
        width: int = None,
        height: int = None,
        theme: str = "Dark",
        topmost: bool = True,
        refresh_seconds: int = DEFAULT_REFRESH_SECONDS,
        icon_animation: bool = DEFAULT_ICON_ANIMATION,
        opacity: float = DEFAULT_WIDGET_OPACITY,
        show_hints: bool = DEFAULT_SHOW_HINTS,
        compact_mode: bool = DEFAULT_COMPACT_MODE,
        show_rain_amount: bool = DEFAULT_SHOW_RAIN_AMOUNT,
        show_prognosis: bool = DEFAULT_SHOW_PROGNOSIS,
        forecast_slots: int = DEFAULT_FORECAST_SLOTS,
        active_icons: Optional[Dict[str, bool]] = None,
    ) -> None:
        self.root = root
        self.demo_mode = demo_mode
        self.city = city or DEFAULT_CITY
        self.latitude = latitude
        self.longitude = longitude
        self.timezone = timezone
        self.width = width or DEFAULT_WIDGET_WIDTH
        self.height = height or DEFAULT_WIDGET_HEIGHT
        self.x = x
        self.y = y
        self.topmost = topmost
        self.refresh_seconds = refresh_seconds
        self.icon_animation = icon_animation
        self.opacity = max(0.6, min(1.0, opacity))
        self.show_hints = show_hints
        self.compact_mode = compact_mode
        self.show_rain_amount = show_rain_amount
        self.show_prognosis = show_prognosis
        self.forecast_slots = max(1, min(6, forecast_slots))
        self.active_icons = active_icons or {icon: True for icon in ICON_TYPES}
        self._after_id = None
        self._pulse_after_id = None
        self._running = True
        self._drag_x = 0
        self._drag_y = 0
        self._pulse_phase = 0

        self.theme = THEMES.get(theme, THEMES["Dark"])

        self.root.overrideredirect(True)
        self.root.attributes("-topmost", self.topmost)
        self.root.attributes("-alpha", self.opacity)
        self.root.configure(bg=self.theme["bg"])
        self.root.geometry(f"{self.width}x{self.height}+{self.x}+{self.y}")
        self.root.protocol("WM_DELETE_WINDOW", self._on_close)
        self.root.bind("<ButtonPress-1>", self._start_move)
        self.root.bind("<B1-Motion>", self._move_window)
        self.root.bind("<Escape>", lambda event: self.close())

        self._load_icons()
        self._build_ui()
        self.refresh_weather()

    def _build_ui(self) -> None:
        self.container = tk.Frame(self.root, bg=self.theme["bg"], bd=0)
        self.container.place(relwidth=1, relheight=1)

        self._frame = tk.Frame(
            self.container,
            bg=self.theme["surface"],
            bd=0,
            highlightthickness=1,
            highlightbackground=self.theme["border"],
            relief="flat",
        )
        self._frame.place(relx=0.025, rely=0.025, relwidth=0.95, relheight=0.95)

        accent = tk.Frame(self._frame, bg=self.theme["accent"], height=4)
        accent.place(relx=0.04, rely=0.04, relwidth=0.18)

        top_bar = tk.Frame(self._frame, bg=self.theme["surface"])
        top_bar.pack(fill="x", padx=18, pady=(14, 6))
        top_bar.bind("<ButtonPress-1>", self._start_move)
        top_bar.bind("<B1-Motion>", self._move_window)

        self.title_label = tk.Label(
            top_bar,
            text=(self.city or DEFAULT_CITY).upper(),
            font=("Segoe UI Semibold", 12),
            bg=self.theme["surface"],
            fg=self.theme["fg"],
        )
        self.title_label.pack(side="left")

        self.provider_label = tk.Label(
            top_bar,
            text="Source: Local",
            font=("Segoe UI", 8),
            bg=self.theme["surface"],
            fg=self.theme["subtext"],
        )
        self.provider_label.pack(side="left", padx=(12, 0), pady=2)

        self.refresh_button = tk.Button(
            top_bar,
            text="↻",
            font=("Segoe UI", 10, "bold"),
            bg=self.theme["surface"],
            fg=self.theme["accent"],
            bd=0,
            activebackground=self.theme["surface"],
            activeforeground=self.theme["fg"],
            command=self.refresh_weather,
            padx=8,
            pady=2,
        )
        self.refresh_button.pack(side="right")

        self.close_button = tk.Button(
            top_bar,
            text="✕",
            font=("Segoe UI", 10, "bold"),
            bg=self.theme["surface"],
            fg=self.theme["subtext"],
            bd=0,
            activebackground=self.theme["surface"],
            activeforeground=self.theme["fg"],
            command=self.close,
            padx=8,
            pady=2,
        )
        self.close_button.pack(side="right")

        content = tk.Frame(self._frame, bg=self.theme["surface"])
        content.pack(fill="both", expand=True, padx=18, pady=(8, 12))
        content.columnconfigure(0, weight=1)
        content.columnconfigure(1, weight=0)

        left_panel = tk.Frame(content, bg=self.theme["surface"])
        left_panel.grid(row=0, column=0, sticky="nsew")

        right_panel = tk.Frame(content, bg=self.theme["surface"])
        right_panel.grid(row=0, column=1, sticky="ne", padx=(16, 0))

        temp_font = font.Font(family="Segoe UI", size=30 if self.compact_mode else 36, weight="bold")
        self.label_temp = tk.Label(
            left_panel,
            text="--°C",
            font=temp_font,
            bg=self.theme["surface"],
            fg=self.theme["fg"],
        )
        self.label_temp.pack(anchor="w")

        self.label_desc = tk.Label(
            left_panel,
            text="Loading weather...",
            font=("Segoe UI", 11 if self.compact_mode else 12),
            bg=self.theme["surface"],
            fg=self.theme["subtext"],
            pady=4,
        )
        self.label_desc.pack(anchor="w")

        self.label_city = tk.Label(
            left_panel,
            text="",
            font=("Segoe UI", 10),
            bg=self.theme["surface"],
            fg=self.theme["city"],
        )
        self.label_city.pack(anchor="w", pady=(6, 0))

        self.label_weather = tk.Label(
            left_panel,
            text="Weather status",
            font=("Segoe UI", 8 if self.compact_mode else 9, "bold"),
            bg=self.theme["bg"],
            fg=self.theme["accent"],
            relief="flat",
            padx=12,
            pady=6,
        )
        self.label_weather.pack(anchor="w", pady=(10, 0))

        metrics_frame = tk.Frame(left_panel, bg=self.theme["surface"])
        metrics_frame.pack(fill="x", pady=(10, 0))

        self.humidity_label = tk.Label(
            metrics_frame,
            text="Humidity: --%",
            font=("Segoe UI", 9),
            bg=self.theme["surface"],
            fg=self.theme["subtext"],
            padx=6,
            pady=8,
            relief="groove",
            bd=0,
            highlightthickness=1,
            highlightbackground=self.theme["border"],
        )
        self.humidity_label.pack(side="left", expand=True, fill="x", padx=3)

        self.wind_label = tk.Label(
            metrics_frame,
            text="Wind: -- km/h",
            font=("Segoe UI", 9),
            bg=self.theme["surface"],
            fg=self.theme["subtext"],
            padx=6,
            pady=8,
            relief="groove",
            bd=0,
            highlightthickness=1,
            highlightbackground=self.theme["border"],
        )
        self.wind_label.pack(side="left", expand=True, fill="x", padx=3)

        self.precipitation_label = tk.Label(
            metrics_frame,
            text="Precipitation: --%",
            font=("Segoe UI", 9),
            bg=self.theme["surface"],
            fg=self.theme["subtext"],
            padx=6,
            pady=8,
            relief="groove",
            bd=0,
            highlightthickness=1,
            highlightbackground=self.theme["border"],
        )
        self.precipitation_label.pack(side="left", expand=True, fill="x", padx=3)

        if self.show_rain_amount:
            self.rain_amount_label = tk.Label(
                metrics_frame,
                text="Rain: -- mm",
                font=("Segoe UI", 9),
                bg=self.theme["surface"],
                fg=self.theme["subtext"],
                padx=6,
                pady=8,
                relief="groove",
                bd=0,
                highlightthickness=1,
                highlightbackground=self.theme["border"],
            )
            self.rain_amount_label.pack(side="left", expand=True, fill="x", padx=3)

        self.forecast_frame = tk.Frame(left_panel, bg=self.theme["surface"])
        self.forecast_frame.pack(fill="x", pady=(8, 0))
        self.forecast_slots = []
        self.forecast_slots_count = self.forecast_slots
        if self.show_prognosis:
            self._build_forecast_view()

        self.icon_wrapper = tk.Frame(right_panel, bg=self.theme["surface"])
        self.icon_wrapper.pack(expand=True, fill="both")

        self.icon_canvas = tk.Canvas(
            self.icon_wrapper,
            width=128,
            height=128,
            bg=self.theme["surface"],
            highlightthickness=0,
        )
        self.icon_canvas.pack(expand=True, pady=4)
        self.icon_canvas.create_oval(
            8,
            8,
            120,
            120,
            fill=self.theme["bg"],
            outline=self.theme["border"],
            width=1,
        )
        self.icon_label = tk.Label(
            self.icon_canvas,
            bg=self.theme["bg"],
        )
        self.icon_canvas.create_window(64, 64, window=self.icon_label)

        self._pulse_layer = tk.Canvas(
            self.icon_canvas,
            width=128,
            height=128,
            bg=self.theme["bg"],
            highlightthickness=0,
        )
        self._pulse_layer.place(relx=0.5, rely=0.5, anchor="center")

        bottom_frame = tk.Frame(self._frame, bg=self.theme["surface"])
        bottom_frame.pack(fill="x", padx=18, pady=(0, 12))

        self.updated_label = tk.Label(
            bottom_frame,
            text="",
            font=("Segoe UI", 8),
            bg=self.theme["surface"],
            fg=self.theme["subtext"],
        )
        self.updated_label.pack(side="left")

        self.hint_label = tk.Label(
            bottom_frame,
            text="Drag anywhere · Esc to close",
            font=("Segoe UI", 8),
            bg=self.theme["surface"],
            fg=self.theme["subtext"],
        )
        if self.show_hints:
            self.hint_label.pack(side="right")
        else:
            self.hint_label.pack_forget()

    def _build_forecast_view(self) -> None:
        for child in self.forecast_frame.winfo_children():
            child.destroy()
        self.forecast_slots = []
        slot_count = self.forecast_slots if isinstance(self.forecast_slots, int) else self.forecast_slots_count
        if not hasattr(self, "forecast_slots_count"):
            self.forecast_slots_count = self.forecast_slots
        for index in range(slot_count):
            slot = tk.Frame(self.forecast_frame, bg=self.theme["surface"], padx=2, pady=2)
            slot.grid(row=0, column=index, sticky="n", padx=3)
            tk.Label(slot, text="--", font=("Segoe UI", 8, "bold"), bg=self.theme["surface"], fg=self.theme["accent"]).pack()
            tk.Label(slot, text="--°", font=("Segoe UI", 8), bg=self.theme["surface"], fg=self.theme["subtext"]).pack()
            tk.Label(slot, text="--%", font=("Segoe UI", 7), bg=self.theme["surface"], fg=self.theme["subtext"]).pack()
            self.forecast_slots.append(slot)

    def _start_move(self, event: tk.Event) -> None:
        self._drag_x = event.x
        self._drag_y = event.y

    def _move_window(self, event: tk.Event) -> None:
        x = event.x_root - self._drag_x
        y = event.y_root - self._drag_y
        self.root.geometry(f"+{x}+{y}")

    def _load_icons(self) -> None:
        self.icons = {}
        if Image is None or ImageTk is None:
            for name in ICON_TYPES:
                self.icons[name] = None
            return

        icon_dir = os.path.join(os.path.dirname(__file__), "icons")
        for name in ICON_TYPES:
            loaded_image = None
            svg_path = os.path.join(icon_dir, f"{name}.svg")
            png_path = os.path.join(icon_dir, f"{name}.png")
            try:
                if os.path.exists(svg_path):
                    img = Image.open(svg_path)
                    img = img.convert("RGBA")
                    img = img.resize((72, 72), Image.LANCZOS)
                    loaded_image = ImageTk.PhotoImage(img)
                elif os.path.exists(png_path):
                    img = Image.open(png_path).resize((72, 72), Image.LANCZOS)
                    loaded_image = ImageTk.PhotoImage(img)
            except Exception:
                loaded_image = None
            self.icons[name] = loaded_image

    def _schedule_refresh(self) -> None:
        if not self._running:
            return
        if self._after_id is not None:
            self.root.after_cancel(self._after_id)
        self._after_id = self.root.after(self.refresh_seconds * 1000, self.refresh_weather)

    def _draw_pulse(self) -> None:
        if not self.icon_animation or self._pulse_layer is None:
            return
        if self._pulse_after_id is not None:
            self.root.after_cancel(self._pulse_after_id)
            self._pulse_after_id = None
        self._pulse_layer.delete("all")
        radius = 22 + (self._pulse_phase % 11)
        color = self.theme["accent"]
        self._pulse_layer.create_oval(
            40 - radius,
            40 - radius,
            40 + radius,
            40 + radius,
            outline=color,
            width=2,
        )
        self._pulse_phase += 1
        if self._running:
            self._pulse_after_id = self.root.after(140, self._draw_pulse)

    def _on_close(self) -> None:
        self._running = False
        if self._after_id is not None:
            self.root.after_cancel(self._after_id)
        if self._pulse_after_id is not None:
            self.root.after_cancel(self._pulse_after_id)
        self.root.destroy()

    def close(self) -> None:
        if self._running:
            self._on_close()

    def refresh_weather(self) -> None:
        """Fetch fresh weather data and update the widget UI."""
        self._after_id = None
        try:
            data = fetch_weather(
                city=self.city,
                latitude=self.latitude,
                longitude=self.longitude,
                timezone=self.timezone,
                demo_mode=self.demo_mode,
            )
            self.label_temp.config(text=f"{data.temperature}°C")
            self.label_desc.config(text=data.description)
            self.label_city.config(text=data.city)
            self.title_label.config(text=(data.city or DEFAULT_CITY).upper())
            self.label_weather.config(text=data.description)

            humidity_text = f"Humidity: {data.humidity}%" if data.humidity is not None else "Humidity: unavailable"
            wind_text = f"Wind: {data.wind_speed} km/h" if data.wind_speed is not None else "Wind: unavailable"
            precipitation_text = (
                f"Precipitation: {data.precipitation_probability}%"
                if data.precipitation_probability is not None
                else "Precipitation: unavailable"
            )
            self.humidity_label.config(text=humidity_text)
            self.wind_label.config(text=wind_text)
            self.precipitation_label.config(text=precipitation_text)
            if hasattr(self, "rain_amount_label"):
                rain_text = f"Rain: {data.precipitation_amount} mm" if data.precipitation_amount is not None else "Rain: unavailable"
                self.rain_amount_label.config(text=rain_text)

            if self.show_prognosis:
                if data.hourly_forecast:
                    self._render_forecast(data.hourly_forecast)
                else:
                    self._clear_forecast()
            else:
                self._clear_forecast()

            provider_text = data.provider or "Unknown"
            self.provider_label.config(text=f"Source: {provider_text}")

            timestamp_text = ""
            if data.timestamp:
                try:
                    timestamp = datetime.fromisoformat(data.timestamp)
                    timestamp_text = timestamp.strftime("Updated %H:%M")
                except ValueError:
                    timestamp_text = f"Updated {data.timestamp}"
            self.updated_label.config(text=timestamp_text)

            icon = self.icons.get(data.icon_name)
            if icon is not None and self.active_icons.get(data.icon_name, True):
                self.icon_label.config(image=icon, text="")
                self.icon_label.image = icon
            else:
                self.icon_label.config(image="")
                self.icon_label.config(text=data.icon_name.title(), fg=self.theme["accent"], font=("Segoe UI", 14, "bold"))

            if self.icon_animation:
                self._draw_pulse()
        except Exception:
            data = build_demo_weather_data(self.city)
            self.label_temp.config(text=f"{data.temperature}°C")
            self.label_desc.config(text=f"Demo: {data.description}")
            self.label_city.config(text=data.city)
            self.label_weather.config(text=data.description)
            self.humidity_label.config(text="Humidity: N/A")
            self.wind_label.config(text="Wind: N/A")
            self.precipitation_label.config(text="Precipitation: N/A")
            if hasattr(self, "rain_amount_label"):
                self.rain_amount_label.config(text="Rain: N/A")
            self.provider_label.config(text="Source: Demo")
            self.updated_label.config(text="")
            if self.show_prognosis:
                self._render_forecast([
                    {"time": "Now", "temperature": data.temperature, "precipitation": 10},
                    {"time": "+30m", "temperature": data.temperature - 0.5, "precipitation": 15},
                    {"time": "+60m", "temperature": data.temperature - 1.0, "precipitation": 20},
                    {"time": "+90m", "temperature": data.temperature - 1.5, "precipitation": 25},
                ])
        if self._running:
            self._schedule_refresh()

    def _render_forecast(self, slots: list[dict]) -> None:
        self.forecast_slots_count = min(self.forecast_slots, len(slots))
        for index, slot in enumerate(slots[:self.forecast_slots_count]):
            if index >= len(self.forecast_slots):
                break
            frame = self.forecast_slots[index]
            for child in frame.winfo_children():
                child.destroy()
            tk.Label(frame, text=str(slot.get("time", "--"))[:8], font=("Segoe UI", 8, "bold"), bg=self.theme["surface"], fg=self.theme["accent"]).pack()
            temp = slot.get("temperature")
            tk.Label(frame, text=f"{temp}°" if temp is not None else "--°", font=("Segoe UI", 8), bg=self.theme["surface"], fg=self.theme["subtext"]).pack()
            precip = slot.get("precipitation")
            tk.Label(frame, text=f"{precip}%" if precip is not None else "--%", font=("Segoe UI", 7), bg=self.theme["surface"], fg=self.theme["subtext"]).pack()

    def _clear_forecast(self) -> None:
        for slot in self.forecast_slots:
            for child in slot.winfo_children():
                child.destroy()
            tk.Label(slot, text="--", font=("Segoe UI", 8, "bold"), bg=self.theme["surface"], fg=self.theme["accent"]).pack()
            tk.Label(slot, text="--°", font=("Segoe UI", 8), bg=self.theme["surface"], fg=self.theme["subtext"]).pack()
            tk.Label(slot, text="--%", font=("Segoe UI", 7), bg=self.theme["surface"], fg=self.theme["subtext"]).pack()
