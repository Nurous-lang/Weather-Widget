import unittest
import tkinter as tk
from unittest.mock import patch

from ui import widget as widget_module
from weather.api import build_demo_weather_data


class ForecastViewTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.root = tk.Tk()
        cls.root.withdraw()

    @classmethod
    def tearDownClass(cls) -> None:
        cls.root.destroy()

    @patch("ui.widget.fetch_weather", return_value=build_demo_weather_data("Berlin"))
    def test_widget_init_builds_requested_forecast_slots(self, _mock_fetch_weather) -> None:
        widget = widget_module.WeatherWidget(
            self.root,
            city="Berlin",
            latitude=52.52,
            longitude=13.405,
            timezone="Europe/Berlin",
            show_prognosis=True,
            forecast_slots=3,
        )

        self.assertEqual(len(widget.forecast_slots), 3)


if __name__ == "__main__":
    unittest.main()
