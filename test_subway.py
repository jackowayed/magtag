import unittest
from unittest.mock import Mock, patch

import subway
import tea_timer


class SubwayTest(unittest.TestCase):
    def test_predictions_across_midnight(self):
        def visit(line, eta):
            return {"MonitoredVehicleJourney": {
                "LineRef": line, "MonitoredCall": {"ExpectedArrivalTime": eta}
            }}
        visits = [visit("J", "2026-01-02T00:06:00Z"),
                  visit("N", "2026-01-01T23:59:00Z"),
                  visit("J", "2026-01-01T23:59:00Z")]
        data = {"ServiceDelivery": {"ResponseTimestamp": "2026-01-01T23:58:00Z",
                                    "StopMonitoringDelivery": {"MonitoredStopVisit": visits}}}
        self.assertEqual(subway.prediction_text(data, "J"), "1, 8 min")
        self.assertEqual(subway.prediction_text(data, "6"), "No arrivals")

    def test_hour_from_selection(self):
        for index in range(4):
            hardware = Mock(neopixels=[None]*4)
            def press(button):
                for i, letter in enumerate("abcd"):
                    setattr(hardware, "button_" + letter + "_pressed", i == button)
            press(1)
            with patch.object(tea_timer, "hardware", hardware, create=True), patch.object(
                tea_timer, "time"
            ) as clock, patch.object(subway, "arrivals", return_value="3 min") as fetch, patch.object(
                tea_timer, "check_elevators", return_value="OK"
            ) as elevator:
                clock.monotonic.side_effect = [0, 0, 1, *range(2, 3603)]
                presses = iter([None, index])
                clock.sleep.side_effect = lambda _: press(next(presses, None))
                tag = Mock()
                tea_timer.subway_mode(tag, "", (False, True, False, False))
                self.assertEqual(fetch.call_count, 120)
                self.assertEqual(fetch.call_args.args[1], subway.ROUTES[index])
                self.assertEqual(elevator.call_count, 30)

    def test_wake_select_and_home_held(self):
        tag = Mock()
        hardware = Mock(button_a_pressed=False, button_b_pressed=False,
                        button_c_pressed=False, button_d_pressed=False)
        with patch.object(tea_timer, "hardware", hardware, create=True), patch.object(
            tea_timer, "time"
        ) as clock, patch.object(subway, "arrivals", return_value="4 min"), patch.object(
            tea_timer, "restore_idle", return_value=(900, "OK", None)
        ), patch.object(tea_timer, "check_elevators", return_value="OK"):
            clock.monotonic.side_effect = range(10)
            presses = iter([True, True, False, True, True])
            clock.sleep.side_effect = lambda _: setattr(hardware, "button_a_pressed", next(presses))
            with self.assertRaises(StopIteration):
                tea_timer.run(tag, wake_b=True)
        titles = [c.args[0] for c in tag.set_text.call_args_list if c.kwargs["index"] == 0]
        self.assertEqual(titles, ["Subway times", "4 min", ""])
