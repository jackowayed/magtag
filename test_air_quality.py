import unittest
from unittest.mock import MagicMock

from air_quality import air_color, check_air, median_pm25


class AirTest(unittest.TestCase):
    def median(self, *rows):
        return median_pm25(dict(time_stamp=2000, fields=[
            "pm2.5", "name", "location_type", "last_seen"
        ], data=rows))

    def test_five_sensors_and_outlier(self):
        self.assertEqual(self.median(
            [5, "Hickory Air", 0, 990], [900, "Western Soma", 0, 995],
            [2, "Alamosquare", 0, 990], [7, "LH Webster", 0, 990],
            [1, "Alamo Square, SF", 0, 990]), 5)

    def test_filter_before_even_median(self):
        self.assertEqual(self.median(
            [0, "Hickory Air", 0, 200], [12, "Western SOMA", 0, 999],
            [88, "Alamosquare", 1, 990], [88, "LH Webster", 0, 199],
            [88, "Alamo Square, SF", None, 990], [88, "Other", 0, 990]), 6)

    def test_no_data(self):
        self.assertIsNone(self.median([None, "Hickory Air", 0, 990],
                                      [5, "Western Soma", 0, None]))
        network = MagicMock()
        network.fetch.side_effect = OSError()
        self.assertEqual(check_air(network, "key"), (0, 0, 0))

    def test_colors(self):
        self.assertEqual(air_color(None), (0, 0, 0))
        self.assertEqual(air_color(9), (0, 255, 0))
        self.assertEqual(air_color(9.1), (255, 255, 0))
        self.assertEqual(air_color(55.5), (255, 0, 0))
