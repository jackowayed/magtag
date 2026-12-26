import unittest
from unittest.mock import MagicMock

from air_quality import air_color, check_air, median_pm25


class AirTest(unittest.TestCase):
    def test_single_request_for_three_outdoor_sensors(self):
        network = MagicMock()
        response = network.fetch.return_value.__enter__.return_value
        response.status_code = 200
        response.json.return_value = dict(
            fields=["sensor_index", "pm2.5"],
            data=[[19153, 7], [51301, 900], [19657, 2]])
        self.assertEqual(check_air(network, "key"), 7)
        network.fetch.assert_called_once_with(
            "https://api.purpleair.com/v1/sensors"
            "?fields=pm2.5&location_type=0&max_age=1800&show_only=19153,51301,19657",
            headers={"X-API-Key": "key"}, timeout=10)

    def test_filter_before_even_median(self):
        payload = dict(fields=["pm2.5"],
                       data=[[0], [12], [None], [float("inf")], [-1]])
        self.assertEqual(median_pm25(payload), 6)

    def test_no_data(self):
        self.assertIsNone(median_pm25(dict(fields=["pm2.5"],
                                          data=[[None], [-1]])))
        network = MagicMock()
        network.fetch.side_effect = OSError()
        self.assertIsNone(check_air(network, "key"))

    def test_colors(self):
        self.assertEqual(air_color(None), (0, 0, 0))
        self.assertEqual(air_color(79.9), (0, 0, 0))
        self.assertEqual(air_color(80), (255, 255, 0))
        self.assertEqual(air_color(99.9), (255, 255, 0))
        self.assertEqual(air_color(100), (255, 126, 0))
        self.assertEqual(air_color(149.9), (255, 126, 0))
        self.assertEqual(air_color(150), (255, 0, 0))
        self.assertEqual(air_color(200), (255, 0, 0))
        self.assertEqual(air_color(200.1), (143, 63, 151))
