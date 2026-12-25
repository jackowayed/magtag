import unittest
from unittest.mock import Mock, PropertyMock, patch

import tea_timer


class ButtonTest(unittest.TestCase):
    @patch.dict("os.environ", {"PURPLEAIR_API_KEY": ""})
    def test_d_checks_once_per_press_after_startup(self):
        hardware = Mock(button_a_pressed=False)
        type(hardware).button_d_pressed = PropertyMock(
            side_effect=[False, False, True, True, False, True]
        )
        with patch.object(tea_timer, "hardware", hardware, create=True), patch.object(
            tea_timer, "check_elevators", return_value="OK"
        ) as check, patch.object(tea_timer, "time") as clock:
            clock.monotonic.side_effect = range(6)
            with self.assertRaises(StopIteration):
                tea_timer.run(Mock())
        self.assertEqual(check.call_count, 3)

    def test_air_runs_independently_every_five_minutes(self):
        hardware = Mock(button_a_pressed=False, neopixels=[None] * 4)
        with patch.object(tea_timer, "hardware", hardware, create=True), patch.object(
            tea_timer, "check_elevators", None
        ), patch.object(tea_timer.os, "getenv", return_value="key"), patch(
            "air_quality.check_air", return_value=(255, 255, 0)
        ) as check, patch.object(tea_timer, "time") as clock:
            clock.monotonic.side_effect = [0, 1, 299, 300]
            with self.assertRaises(StopIteration):
                tea_timer.run(Mock())
        self.assertEqual(check.call_count, 2)
        self.assertEqual(hardware.neopixels, [None, (255, 255, 0), None, None])
