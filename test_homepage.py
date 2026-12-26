import unittest
from unittest.mock import patch

import tea_timer
from build_homepage import PreviewTag, render


class HomepageTest(unittest.TestCase):
    def test_follows_timer_settings_and_layout(self):
        setup = tea_timer.setup_display

        def shifted_layout(tag):
            setup(tag)
            tag.add_text(text_position=(23, 42), text_anchor_point=(1, 0), text_scale=2)
            tag.set_text("Extra", index=6, auto_refresh=False)

        with patch.object(tea_timer, "STEEP_SECONDS", 72), patch.object(
            tea_timer, "setup_display", shifted_layout
        ):
            page = render("A & B\n<Station>")
        self.assertIn(">72s</pre>", page)
        self.assertIn(">🚊 🛗</pre>", page)
        self.assertIn("A &amp; B\n&lt;Station&gt;", page)
        self.assertIn('left: 23px; top: 42px; transform: translate(-100%, 0%); '
                      'font-size: 20px;">Extra</pre>', page)

    def test_idle_replaces_timer(self):
        tag = PreviewTag()
        tea_timer.setup_display(tag)
        tea_timer.show_timer(tag, 30, 45)
        tea_timer.show_idle(tag, "Status")
        self.assertEqual(tag.html().count("<pre "), 3)
        self.assertIn(tag.html(), render("Status"))

    def test_front_panel(self):
        page = render("Status", (255, 0, 0))
        self.assertEqual(page.count('class="led"'), 4)
        self.assertEqual(page.count('class="key"'), 4)
        labels = ["LED 3", "LED 2", "LED 1", "LED 0", "Status", *"ABCD"]
        positions = [page.index(f">{label}</") for label in labels]
        self.assertEqual(positions, sorted(positions))
        self.assertIn('--light: rgb(255, 0, 0)">LED 0', page)

    def test_air_reading_under_led(self):
        page = render("Status", pm=22.4)
        self.assertIn('<span class="led">LED 1</span>', page)
        self.assertIn('--light: rgb(255, 255, 0)">LED 1', render("Status", pm=80))
        self.assertIn("22 ppm", page)
        self.assertIn("23 ppm", render("Status", pm=22.5))
