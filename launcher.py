import json
import os
import threading
import tkinter as tk
from tkinter import messagebox
from typing import Any, Dict, Optional

import requests

from ui.widget import WeatherWidget
from config import (
    CITY_COORDINATES,
    DEFAULT_CITY,
    DEFAULT_COMPACT_MODE,
    DEFAULT_SHOW_HINTS,
    DEFAULT_TOPMOST,
    DEFAULT_WIDGET_OPACITY,
    DEFAULT_SHOW_RAIN_AMOUNT,
    DEFAULT_SHOW_PROGNOSIS,
    DEFAULT_FORECAST_SLOTS,
    ICON_TYPES,
    SETTINGS_FILE,
    THEMES,
)


LOCATION_APIS = [
    "https://ipinfo.io/json",
    "https://ipapi.co/json/",
]


def parse_location_payload(payload: Dict[str, Any]) -> Dict[str, Any]:
    city = payload.get("city") or payload.get("postal") or DEFAULT_CITY
    loc = payload.get("loc")
    latitude = None
    longitude = None
    if isinstance(loc, str):
        parts = [part.strip() for part in loc.split(",") if part.strip()]
        if len(parts) >= 2:
            try:
                latitude = float(parts[0])
                longitude = float(parts[1])
            except ValueError:
                latitude = None
                longitude = None
    if latitude is None:
        latitude = payload.get("latitude") or payload.get("lat")
    if longitude is None:
        longitude = payload.get("longitude") or payload.get("lon")
    timezone = payload.get("timezone") or payload.get("timezone_name") or "Europe/Berlin"
    if latitude is not None and longitude is not None:
        try:
            latitude = float(latitude)
            longitude = float(longitude)
        except (TypeError, ValueError):
            latitude = None
            longitude = None
    return {
        "city": str(city),
        "latitude": latitude,
        "longitude": longitude,
        "timezone": str(timezone),
    }


def detect_location(timeout: int = 5) -> Dict[str, Any]:
    for url in LOCATION_APIS:
        try:
            response = requests.get(url, timeout=timeout)
            response.raise_for_status()
            payload = response.json()
            parsed = parse_location_payload(payload)
            if parsed.get("latitude") is not None and parsed.get("longitude") is not None:
                return parsed
        except Exception:
            continue
    return {
        "city": DEFAULT_CITY,
        "latitude": 52.52,
        "longitude": 13.405,
        "timezone": "Europe/Berlin",
    }


class LauncherApp:
    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.root.title("Weather Widget Launcher")
        self.root.geometry("590x700")
        self.root.resizable(False, False)
        self.widget_instance = None
        self.settings_path = os.path.join(os.path.dirname(__file__), SETTINGS_FILE)
        self.detected_location = None

        self._build_form()
        self._load_settings()
        self._start_autodetect()

    def _start_autodetect(self) -> None:
        self._show_status("Detecting your location...", duration=2000)
        thread = threading.Thread(target=self._autodetect_location, daemon=True)
        thread.start()

    def _autodetect_location(self) -> None:
        location = detect_location()
        self.detected_location = location
        self.root.after(0, lambda: self._apply_detected_location(location))

    def _apply_detected_location(self, location: Dict[str, Any]) -> None:
        if not location:
            return
        if self.city_entry.get().strip() and self.city_entry.get().strip().lower() != DEFAULT_CITY.lower():
            return
        if not self.city_entry.get().strip():
            self.city_entry.delete(0, tk.END)
            self.city_entry.insert(0, str(location.get("city") or DEFAULT_CITY))
        if not self.latitude_entry.get().strip() and location.get("latitude") is not None and location.get("longitude") is not None:
            self.latitude_entry.delete(0, tk.END)
            self.latitude_entry.insert(0, str(location["latitude"]))
            self.longitude_entry.delete(0, tk.END)
            self.longitude_entry.insert(0, str(location["longitude"]))
        if not self.timezone_entry.get().strip() and location.get("timezone"):
            self.timezone_entry.delete(0, tk.END)
            self.timezone_entry.insert(0, str(location["timezone"]))
        self._show_status(f"Location detected: {location.get('city') or DEFAULT_CITY}", duration=3000)

    def _load_settings(self) -> None:
        try:
            with open(self.settings_path, "r", encoding="utf-8") as handle:
                settings = json.load(handle)
        except (FileNotFoundError, ValueError, OSError):
            settings = {}

        self.city_entry.delete(0, tk.END)
        self.city_entry.insert(0, settings.get("city", DEFAULT_CITY))
        self.latitude_entry.delete(0, tk.END)
        self.latitude_entry.insert(0, settings.get("latitude", "52.52"))
        self.longitude_entry.delete(0, tk.END)
        self.longitude_entry.insert(0, settings.get("longitude", "13.405"))
        self.timezone_entry.delete(0, tk.END)
        self.timezone_entry.insert(0, settings.get("timezone", "Europe/Berlin"))
        self.window_x_entry.delete(0, tk.END)
        self.window_x_entry.insert(0, settings.get("x", "20"))
        self.window_y_entry.delete(0, tk.END)
        self.window_y_entry.insert(0, settings.get("y", "20"))
        self.width_entry.delete(0, tk.END)
        self.width_entry.insert(0, settings.get("width", "320"))
        self.height_entry.delete(0, tk.END)
        self.height_entry.insert(0, settings.get("height", "180"))
        self.theme_var.set(settings.get("theme", "Dark"))
        self.demo_var.set(settings.get("demo_mode", False))
        self.topmost_var.set(settings.get("topmost", DEFAULT_TOPMOST))
        self.icon_animation_var.set(settings.get("icon_animation", True))
        self.opacity_var.set(float(settings.get("opacity", DEFAULT_WIDGET_OPACITY)))
        self.show_hints_var.set(settings.get("show_hints", DEFAULT_SHOW_HINTS))
        self.compact_mode_var.set(settings.get("compact_mode", DEFAULT_COMPACT_MODE))
        self.show_rain_amount_var.set(settings.get("show_rain_amount", DEFAULT_SHOW_RAIN_AMOUNT))
        self.show_prognosis_var.set(settings.get("show_prognosis", DEFAULT_SHOW_PROGNOSIS))
        self.forecast_slots_var.set(int(settings.get("forecast_slots", DEFAULT_FORECAST_SLOTS)))
        for icon in ICON_TYPES:
            self.active_icon_vars[icon].set(settings.get("icon_" + icon, True))
        self.desktop_only_var.set(settings.get("desktop_only", False))

    def _save_settings(self) -> None:
        settings = {
            "city": self.city_entry.get().strip(),
            "latitude": self.latitude_entry.get().strip(),
            "longitude": self.longitude_entry.get().strip(),
            "timezone": self.timezone_entry.get().strip(),
            "x": self.window_x_entry.get().strip(),
            "y": self.window_y_entry.get().strip(),
            "width": self.width_entry.get().strip(),
            "height": self.height_entry.get().strip(),
            "theme": self.theme_var.get(),
            "demo_mode": self.demo_var.get(),
            "topmost": self.topmost_var.get(),
            "icon_animation": self.icon_animation_var.get(),
            "opacity": round(float(self.opacity_var.get()), 2),
            "show_hints": self.show_hints_var.get(),
            "compact_mode": self.compact_mode_var.get(),
            "show_rain_amount": self.show_rain_amount_var.get(),
            "show_prognosis": self.show_prognosis_var.get(),
            "forecast_slots": int(self.forecast_slots_var.get()),
            "desktop_only": self.desktop_only_var.get(),
        }
        for icon in ICON_TYPES:
            settings[f"icon_{icon}"] = self.active_icon_vars[icon].get()
        try:
            with open(self.settings_path, "w", encoding="utf-8") as handle:
                json.dump(settings, handle, indent=2)
            self._show_status("Settings saved.")
        except OSError:
            self._show_status("Unable to save settings.")

    def _build_form(self) -> None:
        self.root.configure(bg="#0f172a")
        self.root.geometry("590x700")

        header = tk.Frame(self.root, bg="#0f172a")
        header.pack(fill="x", pady=(16, 6))

        tk.Label(
            header,
            text="Weather Launcher",
            bg="#0f172a",
            fg="#f8fafc",
            font=("Segoe UI Semibold", 18),
        ).pack()
        tk.Label(
            header,
            text="Modernize your widget settings, choose a city preset, then launch with one click.",
            bg="#0f172a",
            fg="#94a3b8",
            font=("Segoe UI", 10),
        ).pack(pady=(6, 0))

        content = tk.Frame(self.root, bg="#0f172a", padx=20, pady=0)
        content.pack(fill="both", expand=True)

        general_card = tk.Frame(content, bg="#111827", bd=0, highlightthickness=1, highlightbackground="#334155", padx=18, pady=18)
        general_card.pack(fill="x", pady=(0, 16))
        general_card.columnconfigure(0, weight=1)
        general_card.columnconfigure(1, weight=1)

        self._add_label_entry(general_card, "City", 0, 0, "Berlin", columnspan=2)
        self.city_entry.bind("<FocusOut>", lambda event: self._fill_city_coordinates())
        self._add_label_entry(general_card, "Latitude", 1, 0, "52.52")
        self._add_label_entry(general_card, "Longitude", 1, 1, "13.405")
        self._add_label_entry(general_card, "Timezone", 2, 0, "Europe/Berlin")
        self._add_label_entry(general_card, "Width", 2, 1, "320")
        self._add_label_entry(general_card, "Window X", 3, 0, "20")
        self._add_label_entry(general_card, "Window Y", 3, 1, "20")
        self._add_label_entry(general_card, "Height", 4, 0, "180")

        tk.Label(general_card, text="Theme", fg="#cbd5e1", bg="#111827").grid(row=10, column=0, sticky="w", padx=(10, 0), pady=(14, 0))
        self.theme_var = tk.StringVar(value="Dark")
        self.theme_menu = tk.OptionMenu(general_card, self.theme_var, *THEMES.keys())
        self.theme_menu.config(width=18, bg="#0f172a", fg="#f8fafc", activebackground="#334155", activeforeground="#f8fafc")
        self.theme_menu.grid(row=10, column=0, sticky="e", padx=(0, 10), pady=(14, 0))

        tk.Label(general_card, text="Presets", fg="#cbd5e1", bg="#111827").grid(row=10, column=1, sticky="w", padx=(10, 0), pady=(14, 0))
        self.preset_var = tk.StringVar(value="Select city")
        self.preset_menu = tk.OptionMenu(
            general_card,
            self.preset_var,
            *[city.title() for city in CITY_COORDINATES],
            command=lambda value: self._on_preset_selected(str(value)),
        )
        self.preset_menu.config(width=18, bg="#0f172a", fg="#f8fafc", activebackground="#334155", activeforeground="#f8fafc")
        self.preset_menu.grid(row=10, column=1, sticky="e", padx=(0, 10), pady=(14, 0))

        control_card = tk.Frame(content, bg="#111827", bd=0, highlightthickness=1, highlightbackground="#334155", padx=18, pady=18)
        control_card.pack(fill="x", pady=(0, 16))

        self.demo_var = tk.BooleanVar(value=False)
        self.topmost_var = tk.BooleanVar(value=DEFAULT_TOPMOST)
        self.desktop_only_var = tk.BooleanVar(value=False)
        self.icon_animation_var = tk.BooleanVar(value=True)
        self.opacity_var = tk.DoubleVar(value=DEFAULT_WIDGET_OPACITY)
        self.show_hints_var = tk.BooleanVar(value=DEFAULT_SHOW_HINTS)
        self.compact_mode_var = tk.BooleanVar(value=DEFAULT_COMPACT_MODE)
        self.show_rain_amount_var = tk.BooleanVar(value=DEFAULT_SHOW_RAIN_AMOUNT)
        self.show_prognosis_var = tk.BooleanVar(value=DEFAULT_SHOW_PROGNOSIS)
        self.forecast_slots_var = tk.IntVar(value=DEFAULT_FORECAST_SLOTS)

        tk.Checkbutton(
            control_card,
            text="Demo mode",
            variable=self.demo_var,
            fg="#f8fafc",
            bg="#111827",
            activebackground="#111827",
            activeforeground="#f8fafc",
            selectcolor="#0f172a",
            bd=0,
        ).grid(row=0, column=0, sticky="w", pady=(0, 8))
        tk.Checkbutton(
            control_card,
            text="Always on top",
            variable=self.topmost_var,
            fg="#f8fafc",
            bg="#111827",
            activebackground="#111827",
            activeforeground="#f8fafc",
            selectcolor="#0f172a",
            bd=0,
        ).grid(row=0, column=1, sticky="w", pady=(0, 8), padx=(30, 0))
        tk.Checkbutton(
            control_card,
            text="Only show on desktop",
            variable=self.desktop_only_var,
            fg="#f8fafc",
            bg="#111827",
            activebackground="#111827",
            activeforeground="#f8fafc",
            selectcolor="#0f172a",
            bd=0,
        ).grid(row=1, column=0, sticky="w", pady=(0, 8))
        tk.Checkbutton(
            control_card,
            text="Icon pulse animation",
            variable=self.icon_animation_var,
            fg="#f8fafc",
            bg="#111827",
            activebackground="#111827",
            activeforeground="#f8fafc",
            selectcolor="#0f172a",
            bd=0,
        ).grid(row=1, column=1, sticky="w", pady=(0, 8), padx=(30, 0))

        tk.Label(control_card, text="Opacity", fg="#cbd5e1", bg="#111827").grid(row=2, column=0, sticky="w", pady=(6, 2))
        opacity_scale = tk.Scale(
            control_card,
            variable=self.opacity_var,
            from_=0.6,
            to_=1.0,
            resolution=0.01,
            orient="horizontal",
            length=180,
            showvalue=True,
            bg="#111827",
            fg="#f8fafc",
            highlightthickness=0,
        )
        opacity_scale.grid(row=2, column=1, sticky="we", pady=(6, 2), padx=(20, 0))

        tk.Checkbutton(
            control_card,
            text="Show hints",
            variable=self.show_hints_var,
            fg="#f8fafc",
            bg="#111827",
            activebackground="#111827",
            activeforeground="#f8fafc",
            selectcolor="#0f172a",
            bd=0,
        ).grid(row=3, column=0, sticky="w", pady=(4, 4))
        tk.Checkbutton(
            control_card,
            text="Compact layout",
            variable=self.compact_mode_var,
            fg="#f8fafc",
            bg="#111827",
            activebackground="#111827",
            activeforeground="#f8fafc",
            selectcolor="#0f172a",
            bd=0,
        ).grid(row=3, column=1, sticky="w", pady=(4, 4), padx=(30, 0))

        self.advanced_toggle = tk.Button(
            control_card,
            text="Show advanced settings",
            command=self._toggle_advanced_options,
            bg="#2563eb",
            fg="#ffffff",
            bd=0,
            activebackground="#3b82f6",
        )
        self.advanced_toggle.grid(row=4, column=0, columnspan=2, sticky="we", pady=(12, 0))

        tk.Checkbutton(
            control_card,
            text="Show rain amount",
            variable=self.show_rain_amount_var,
            fg="#f8fafc",
            bg="#111827",
            activebackground="#111827",
            activeforeground="#f8fafc",
            selectcolor="#0f172a",
            bd=0,
        ).grid(row=5, column=0, sticky="w", pady=(4, 4))
        tk.Checkbutton(
            control_card,
            text="Show prognosis",
            variable=self.show_prognosis_var,
            fg="#f8fafc",
            bg="#111827",
            activebackground="#111827",
            activeforeground="#f8fafc",
            selectcolor="#0f172a",
            bd=0,
        ).grid(row=5, column=1, sticky="w", pady=(4, 4), padx=(30, 0))

        tk.Label(control_card, text="Forecast slots", fg="#cbd5e1", bg="#111827").grid(row=6, column=0, sticky="w", pady=(4, 2))
        forecast_scale = tk.Scale(
            control_card,
            variable=self.forecast_slots_var,
            from_=1,
            to_=6,
            orient="horizontal",
            length=180,
            showvalue=True,
            bg="#111827",
            fg="#f8fafc",
            highlightthickness=0,
        )
        forecast_scale.grid(row=6, column=1, sticky="we", pady=(4, 2), padx=(20, 0))

        self.advanced_frame = tk.Frame(content, bg="#111827", bd=0, highlightthickness=1, highlightbackground="#334155", padx=18, pady=14)
        self.advanced_frame.pack(fill="x", pady=(0, 16))
        self.advanced_frame.pack_forget()

        icon_card = tk.LabelFrame(
            self.advanced_frame,
            text="Icon Controls",
            bg="#111827",
            fg="#f8fafc",
            bd=0,
            padx=12,
            pady=10,
            labelanchor="n",
        )
        icon_card.pack(fill="x")

        self.active_icon_vars = {icon: tk.BooleanVar(value=True) for icon in ICON_TYPES}
        for index, icon in enumerate(ICON_TYPES):
            row = index // 2
            col = index % 2
            tk.Checkbutton(
                icon_card,
                text=icon.title(),
                variable=self.active_icon_vars[icon],
                fg="#f8fafc",
                bg="#111827",
                activebackground="#111827",
                activeforeground="#f8fafc",
                selectcolor="#0f172a",
                bd=0,
            ).grid(row=row, column=col, sticky="w", padx=12, pady=6)

        button_frame = tk.Frame(content, bg="#0f172a")
        button_frame.pack(fill="x", pady=(0, 8))

        self.open_button = tk.Button(
            button_frame,
            text="Open Widget",
            width=14,
            bg="#3b82f6",
            fg="#ffffff",
            bd=0,
            activebackground="#60a5fa",
            command=self.open_widget,
        )
        self.open_button.pack(side="left", padx=(0, 8))

        self.apply_button = tk.Button(
            button_frame,
            text="Apply & Open",
            width=14,
            bg="#2563eb",
            fg="#ffffff",
            bd=0,
            activebackground="#60a5fa",
            command=self.apply_settings,
        )
        self.apply_button.pack(side="left", padx=(0, 8))

        self.save_button = tk.Button(
            button_frame,
            text="Save Settings",
            width=14,
            bg="#10b981",
            fg="#ffffff",
            bd=0,
            activebackground="#34d399",
            command=self._save_settings,
        )
        self.save_button.pack(side="left", padx=(0, 8))

        self.restore_button = tk.Button(
            button_frame,
            text="Restore Defaults",
            width=14,
            bg="#475569",
            fg="#ffffff",
            bd=0,
            activebackground="#64748b",
            command=self._restore_defaults,
        )
        self.restore_button.pack(side="left", padx=(0, 8))

        self.reset_button = tk.Button(
            button_frame,
            text="Reset Size",
            width=12,
            bg="#334155",
            fg="#ffffff",
            bd=0,
            activebackground="#475569",
            command=self._reset_window_defaults,
        )
        self.reset_button.pack(side="left")

        self.status_label = tk.Label(
            self.root,
            text="",
            bg="#0f172a",
            fg="#7dd3fc",
            font=("Segoe UI", 9),
            pady=8,
        )
        self.status_label.pack(fill="x")

    def _add_label_entry(self, parent: tk.Frame, text: str, row: int, column: int, default: str, columnspan: int = 1) -> None:
        tk.Label(parent, text=f"{text}", fg="#cbd5e1", bg="#111827", anchor="w").grid(row=row * 2, column=column, columnspan=columnspan, sticky="w", pady=(0, 4), padx=(10, 0))
        entry = tk.Entry(parent, width=24 if columnspan == 1 else 52, bg="#0f172a", fg="#f8fafc", insertbackground="#f8fafc", bd=0, relief="flat")
        entry.insert(0, default)
        entry.grid(row=row * 2 + 1, column=column, columnspan=columnspan, sticky="we", pady=(0, 10), padx=(10, 0))
        setattr(self, f"{text.lower().replace(' ', '_')}_entry", entry)

    def _show_status(self, message: str, duration: int = 3000) -> None:
        self.status_label.config(text=message)
        self.root.after(duration, lambda: self.status_label.config(text=""))

    def _restore_defaults(self) -> None:
        self.city_entry.delete(0, tk.END)
        self.city_entry.insert(0, DEFAULT_CITY)
        self.latitude_entry.delete(0, tk.END)
        self.latitude_entry.insert(0, "52.52")
        self.longitude_entry.delete(0, tk.END)
        self.longitude_entry.insert(0, "13.405")
        self.timezone_entry.delete(0, tk.END)
        self.timezone_entry.insert(0, "Europe/Berlin")
        self.window_x_entry.delete(0, tk.END)
        self.window_x_entry.insert(0, "20")
        self.window_y_entry.delete(0, tk.END)
        self.window_y_entry.insert(0, "20")
        self.width_entry.delete(0, tk.END)
        self.width_entry.insert(0, "320")
        self.height_entry.delete(0, tk.END)
        self.height_entry.insert(0, "180")
        self.theme_var.set("Dark")
        self.demo_var.set(False)
        self.topmost_var.set(DEFAULT_TOPMOST)
        self.desktop_only_var.set(False)
        self.icon_animation_var.set(True)
        self.opacity_var.set(DEFAULT_WIDGET_OPACITY)
        self.show_hints_var.set(DEFAULT_SHOW_HINTS)
        self.compact_mode_var.set(DEFAULT_COMPACT_MODE)
        self.show_rain_amount_var.set(DEFAULT_SHOW_RAIN_AMOUNT)
        self.show_prognosis_var.set(DEFAULT_SHOW_PROGNOSIS)
        self.forecast_slots_var.set(DEFAULT_FORECAST_SLOTS)
        self.preset_var.set("Select city")
        for icon in ICON_TYPES:
            self.active_icon_vars[icon].set(True)
        self._show_status("Defaults restored. Click Save or Apply to use them.")

    def _toggle_advanced_options(self) -> None:
        if self.advanced_frame.winfo_ismapped():
            self.advanced_frame.pack_forget()
            self.advanced_toggle.config(text="Show advanced settings")
        else:
            self.advanced_frame.pack(fill="x", pady=(0, 16))
            self.advanced_toggle.config(text="Hide advanced settings")
            self.root.update_idletasks()

    def _reset_window_defaults(self) -> None:
        self.window_x_entry.delete(0, tk.END)
        self.window_x_entry.insert(0, "20")
        self.window_y_entry.delete(0, tk.END)
        self.window_y_entry.insert(0, "20")
        self.width_entry.delete(0, tk.END)
        self.width_entry.insert(0, "320")
        self.height_entry.delete(0, tk.END)
        self.height_entry.insert(0, "180")
        self._show_status("Widget size and position reset.")

    def _on_preset_selected(self, value: str) -> None:
        city = value.strip()
        if not city:
            return
        normalized = city.lower()
        coords = CITY_COORDINATES.get(normalized)
        if coords is None:
            self._show_status(f"No preset coordinates for {city}.")
            return
        self.city_entry.delete(0, tk.END)
        self.city_entry.insert(0, city)
        latitude, longitude, timezone = coords
        self.latitude_entry.delete(0, tk.END)
        self.latitude_entry.insert(0, str(latitude))
        self.longitude_entry.delete(0, tk.END)
        self.longitude_entry.insert(0, str(longitude))
        self.timezone_entry.delete(0, tk.END)
        self.timezone_entry.insert(0, timezone)
        self._show_status(f"Filled coordinates for {city}.")

    def open_widget(self) -> None:
        city = self.city_entry.get().strip()
        if city:
            normalized_city = city.lower()
            if normalized_city in CITY_COORDINATES:
                self._fill_city_coordinates(force=True)
            elif not self.latitude_entry.get().strip() or not self.longitude_entry.get().strip():
                self._fill_city_coordinates()

        try:
            latitude = float(self.latitude_entry.get().strip())
            longitude = float(self.longitude_entry.get().strip())
            x = int(self.window_x_entry.get().strip())
            y = int(self.window_y_entry.get().strip())
            width = max(220, int(self.width_entry.get().strip()))
            height = max(140, int(self.height_entry.get().strip()))
        except ValueError:
            messagebox.showerror("Invalid input", "Latitude, longitude, position, and size must be numeric.")
            return

        if self.widget_instance is not None:
            self.close_widget()

        widget_root = tk.Toplevel(self.root)
        if self.desktop_only_var.get():
            widget_root.attributes("-toolwindow", True)

        active_icons = {icon: var.get() for icon, var in self.active_icon_vars.items()}

        self.widget_instance = WeatherWidget(
            widget_root,
            demo_mode=self.demo_var.get(),
            city=self.city_entry.get().strip() or "Berlin",
            latitude=latitude,
            longitude=longitude,
            timezone=self.timezone_entry.get().strip() or "Europe/Berlin",
            x=x,
            y=y,
            width=width,
            height=height,
            theme=self.theme_var.get(),
            topmost=self.topmost_var.get(),
            icon_animation=self.icon_animation_var.get(),
            opacity=float(self.opacity_var.get()),
            show_hints=self.show_hints_var.get(),
            compact_mode=self.compact_mode_var.get(),
            show_rain_amount=self.show_rain_amount_var.get(),
            show_prognosis=self.show_prognosis_var.get(),
            forecast_slots=int(self.forecast_slots_var.get()),
            active_icons=active_icons,
        )
        self._show_status("Widget opened with current settings.")

    def apply_settings(self) -> None:
        self._save_settings()
        self.open_widget()
        self._show_status("Settings applied and widget launched.")

    def _fill_city_coordinates(self, force: bool = False) -> bool:
        city = self.city_entry.get().strip()
        if not city:
            if force:
                messagebox.showinfo("City required", "Enter a city name before autofilling coordinates.")
            return False

        normalized = city.lower()
        coords = CITY_COORDINATES.get(normalized)
        if coords is None:
            if force:
                messagebox.showinfo(
                    "No city mapping",
                    f"No saved coordinates available for '{city}'.\nUse the latitude and longitude fields manually."
                )
            return False

        if force or not self.latitude_entry.get().strip() or not self.longitude_entry.get().strip():
            latitude, longitude, timezone = coords
            self.latitude_entry.delete(0, tk.END)
            self.latitude_entry.insert(0, str(latitude))
            self.longitude_entry.delete(0, tk.END)
            self.longitude_entry.insert(0, str(longitude))
            self.timezone_entry.delete(0, tk.END)
            self.timezone_entry.insert(0, timezone)
            self._show_status(f"Coordinates updated for {city.title()}.")

        return True

    def close_widget(self) -> None:
        if self.widget_instance is None:
            return
        try:
            self.widget_instance.close()
        except Exception:
            pass
        self.widget_instance = None


def main() -> None:
    root = tk.Tk()
    LauncherApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()


if __name__ == "__main__":
    main()
