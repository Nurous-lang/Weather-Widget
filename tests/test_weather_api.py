import unittest

from weather.api import build_demo_weather_data, parse_weather_payload


class WeatherApiTests(unittest.TestCase):
    def test_parse_weather_payload_maps_known_codes(self) -> None:
        payload = {"current": {"temperature_2m": 18.4, "weather_code": 61}}

        data = parse_weather_payload(payload, city="Berlin")

        self.assertEqual(data.temperature, 18.4)
        self.assertEqual(data.description, "Leichter Regen")
        self.assertEqual(data.icon_name, "rain")
        self.assertEqual(data.city, "Berlin")

    def test_parse_weather_payload_supports_current_key(self) -> None:
        payload = {
            "current": {
                "temperature_2m": 18.4,
                "weather_code": 61,
                "windspeed_10m": 12.5,
            },
            "hourly": {
                "relativehumidity_2m": [65],
                "precipitation_probability": [20],
            },
        }

        data = parse_weather_payload(payload, city="Berlin")

        self.assertEqual(data.temperature, 18.4)
        self.assertEqual(data.description, "Leichter Regen")
        self.assertEqual(data.icon_name, "rain")
        self.assertEqual(data.humidity, 65.0)
        self.assertEqual(data.wind_speed, 12.5)
        self.assertEqual(data.precipitation_probability, 20.0)

    def test_build_demo_weather_data_returns_sample_values(self) -> None:
        data = build_demo_weather_data("Test City")

        self.assertEqual(data.city, "Test City")
        self.assertIn(data.description, {"Klarer Himmel", "Bewölkt", "Leichter Regen", "Gewitter"})
        self.assertIn(data.icon_name, {"sunny", "cloudy", "rain", "snow", "storm"})


if __name__ == "__main__":
    unittest.main()
