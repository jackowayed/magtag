import unittest
from unittest.mock import MagicMock

from air_quality import air_color, check_air, median_pm25


class AirTest(unittest.TestCase):
    def test_single_request_for_three_outdoor_sensors(self):
        network = MagicMock()
        response = network.fetch.return_value.__enter__.return_value
        response.status_code = 200
        response.json.return_value = dict(
            time_stamp=2000, fields=["sensor_index", "pm2.5", "last_seen"],
            data=[[19153, 7, 990], [51301, 900, 995], [19657, 2, 990]])
        self.assertEqual(check_air(network, "key"), 7)
        network.fetch.assert_called_once_with(
            "https://api.purpleair.com/v1/sensors"
            "?fields=last_seen,pm2.5&location_type=0&max_age=1800&show_only=19153,51301,19657",
            headers={"X-API-Key": "key"}, timeout=10)

    def test_filter_before_even_median(self):
        payload = dict(time_stamp=2000, fields=["pm2.5", "last_seen"],
                       data=[[0, 200], [12, 999], [88, 199], [88, 2001], [-1, 990]])
        self.assertEqual(median_pm25(payload), 6)

    def test_no_data(self):
        self.assertIsNone(median_pm25(dict(time_stamp=2000, fields=["pm2.5", "last_seen"],
                                          data=[[None, 990], [5, None]])))
        network = MagicMock()
        network.fetch.side_effect = OSError()
        self.assertIsNone(check_air(network, "key"))

    def test_colors(self):
        self.assertEqual(air_color(None), (0, 0, 0))
        self.assertEqual(air_color(9), (0, 255, 0))
        self.assertEqual(air_color(9.1), (255, 255, 0))
        self.assertEqual(air_color(55.5), (255, 0, 0))
