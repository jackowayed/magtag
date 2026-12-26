import unittest
from unittest.mock import MagicMock

from air_quality import DISCOVERY, read_air, air_color, check_air, median_pm25


class AirTest(unittest.TestCase):
    def test_discover_then_reuse_ids(self):
        stations = dict(fields=["name", "sensor_index"], data=[
            ["Hickory Air", 10], [" Western SOMA ", 20], ["Other", 30],
            ["Alamosquare", 40], ["LH Webster", 50], ["Alamo Square, SF", 60]])
        sample = dict(time_stamp=2000, fields=["pm2.5", "last_seen"],
                      data=[[5, 990], [900, 995], [2, 990], [7, 990], [1, 990]])
        fetch = MagicMock(side_effect=[stations, sample, sample, stations, sample])
        cache = []
        for now in (0, 1800, 86400):
            self.assertEqual(read_air(fetch, cache, now), 5)
        urls = [call.args[0] for call in fetch.call_args_list]
        self.assertEqual(urls, [DISCOVERY, urls[1], urls[1], DISCOVERY, urls[1]])
        self.assertIn("location_type=0", urls[1])
        self.assertIn("fields=last_seen,pm2.5&max_age=1800&show_only=10,20,40,50,60", urls[1])

    def test_no_matches_never_fetches_unfiltered_readings(self):
        fetch = MagicMock(return_value=dict(fields=["sensor_index", "name"], data=[]))
        self.assertIsNone(read_air(fetch, [], 0))
        fetch.assert_called_once_with(DISCOVERY)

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
