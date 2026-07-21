import unittest

from launcher import parse_location_payload


class LocationDetectionTests(unittest.TestCase):
    def test_parse_location_payload_from_ipinfo(self) -> None:
        payload = {
            "city": "Berlin",
            "region": "Berlin",
            "loc": "52.52,13.405",
            "timezone": "Europe/Berlin",
        }

        result = parse_location_payload(payload)

        self.assertEqual(result["city"], "Berlin")
        self.assertEqual(result["latitude"], 52.52)
        self.assertEqual(result["longitude"], 13.405)
        self.assertEqual(result["timezone"], "Europe/Berlin")

    def test_parse_location_payload_from_ipapi(self) -> None:
        payload = {
            "city": "London",
            "lat": 51.5074,
            "lon": -0.1278,
            "timezone": "Europe/London",
        }

        result = parse_location_payload(payload)

        self.assertEqual(result["city"], "London")
        self.assertEqual(result["latitude"], 51.5074)
        self.assertEqual(result["longitude"], -0.1278)
        self.assertEqual(result["timezone"], "Europe/London")


if __name__ == "__main__":
    unittest.main()
