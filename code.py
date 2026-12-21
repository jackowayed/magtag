"""45-second tea timer for the Adafruit MagTag running CircuitPython."""

import time
from adafruit_magtag.magtag import MagTag

from elevators import CHECK_SECONDS, check_elevators

STEEP_SECONDS = 45
UPDATE_SECONDS = 5

tag = MagTag()
hardware = tag.peripherals
hardware.neopixel_disable = False
hardware.neopixels.brightness = 0.3
tag.add_text(text_position=(148, 64), text_anchor_point=(0.5, 0.5), text_scale=3)


def wait_until(deadline):
    while True:
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            return
        time.sleep(min(remaining, 0.05))


def steep():
    # Include the e-paper refresh time in the steep.
    finish = time.monotonic() + STEEP_SECONDS
    for seconds in range(STEEP_SECONDS, 0, -UPDATE_SECONDS):
        if seconds == 5:
            hardware.neopixels[3] = (255, 0, 0)

        next_update = finish - seconds + UPDATE_SECONDS
        tag.set_text("{} s left".format(seconds), auto_refresh=False)
        # Retry a busy display only until the next countdown tick.
        while time.monotonic() < next_update:
            try:
                tag.graphics.display.refresh()
                break
            except RuntimeError:
                time.sleep(0.05)
        wait_until(next_update)

    hardware.neopixels[3] = (0, 0, 0)

    # Ring before refreshing so the display cannot delay the alarm.
    for _ in range(3):
        hardware.play_tone(1568, 0.14)
        hardware.play_tone(2093, 0.25)
        time.sleep(0.12)
    tag.set_text("Tea ready!")


tag.set_text("Press A")
next_check = 0
while True:
    if hardware.button_a_pressed:
        steep()
        # A held button should only start one timer.
        while hardware.button_a_pressed:
            time.sleep(0.02)
    if time.monotonic() >= next_check:
        next_check = time.monotonic() + CHECK_SECONDS
        check_elevators(tag.network, hardware.neopixels)
    time.sleep(0.02)
