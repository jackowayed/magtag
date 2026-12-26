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
            clock.monotonic.side_effect = range(9)
            with self.assertRaises(StopIteration):
                tea_timer.run(Mock())
        self.assertEqual(check.call_count, 3)

    def test_air_runs_independently_every_thirty_minutes(self):
        hardware = Mock(button_a_pressed=False, neopixels=[None] * 4)
        with patch.object(tea_timer, "hardware", hardware, create=True), patch.object(
            tea_timer, "check_elevators", None
        ), patch.object(tea_timer.os, "getenv", return_value="key"), patch(
            "air_quality.check_air", return_value=12.35
        ) as check, patch.object(tea_timer, "time") as clock:
            clock.monotonic.side_effect = [0, 0, 1, 1799, 1800, 1800]
            with self.assertRaises(StopIteration):
                tea_timer.run(Mock())
        self.assertEqual(check.call_count, 2)
        self.assertEqual(hardware.neopixels, [None, (255, 255, 0), None, None])

    def test_sleep_preserves_deadline_and_reading_for_button_a(self):
        alarms = Mock(sleep_memory=bytearray(512))
        with patch.object(tea_timer, "alarms", alarms, create=True), patch.object(
            tea_timer, "board", create=True
        ) as board, patch.object(tea_timer, "hardware", create=True) as hardware, patch.object(
            tea_timer, "time"
        ) as clock:
            clock.time.side_effect = [10000, 10600]
            clock.monotonic.side_effect = [10, 2]
            tea_timer.sleep_until_check(1800, "Muni", 12.35, [96000, [11, 22]])
            hardware.deinit.assert_called_once()
            alarms.time.TimeAlarm.assert_called_once_with(monotonic_time=1800)
            for pin in (board.BUTTON_A, board.BUTTON_D):
                alarms.pin.PinAlarm.assert_any_call(pin=pin, value=False, pull=True)
            alarms.exit_and_deep_sleep_until_alarms.assert_called_once()
            cache = []
            self.assertEqual(tea_timer.restore_idle(cache), (1192, "Muni", 12.35))
            self.assertEqual(cache, [96000, [11, 22]])

    def test_released_wake_press_starts_tea_before_network(self):
        tag = Mock()
        hardware = Mock(button_a_pressed=False, button_d_pressed=False, neopixels=[None]*4)
        with patch.object(tea_timer, "hardware", hardware, create=True), patch.object(
            tea_timer, "restore_idle", return_value=(900, "OK", 12.35)
        ), patch.object(tea_timer, "time") as clock:
            clock.monotonic.side_effect = [1]
            with self.assertRaises(StopIteration):
                tea_timer.run(tag, wake_a=True)
        tag.set_text.assert_any_call("45s left", index=0, auto_refresh=False)
        tag.network.fetch.assert_not_called()
