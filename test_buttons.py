import unittest
from unittest.mock import Mock, PropertyMock, patch

import tea_timer


class ButtonTest(unittest.TestCase):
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
