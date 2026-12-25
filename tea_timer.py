"""45-second tea timer for the Adafruit MagTag running CircuitPython."""

import math
import time
from adafruit_magtag.magtag import MagTag

try:
    from elevators import CHECK_SECONDS, check_elevators
except ImportError:
    check_elevators = None

STEEP_SECONDS = 45
UPDATE_SECONDS = 5

tag = MagTag()
hardware = tag.peripherals
hardware.neopixel_disable = False
hardware.neopixels.brightness = 0.3
tag.add_text(text_position=(148, 64), text_anchor_point=(0.5, 0.5), text_scale=3)


def steep():
    # Keep countdown ticks anchored to the start, even during display refreshes.
    start = time.monotonic()
    total = STEEP_SECONDS
    displayed_seconds = None
    was_pressed = True
    refresh_pending = False

    while True:
        now = time.monotonic()
        if now >= start + total:
            break

        pressed = hardware.button_a_pressed
        if pressed and not was_pressed:
            total += STEEP_SECONDS

        was_pressed = pressed
        seconds = math.ceil((start + total - now) / UPDATE_SECONDS) * UPDATE_SECONDS
        if seconds != displayed_seconds:
            displayed_seconds = seconds
            if seconds <= 5:
                hardware.neopixels[3] = (255, 0, 0)
            elif seconds <= 15:
                hardware.neopixels[3] = (255, 255, 0)
            else:
                hardware.neopixels[3] = (0, 0, 0)
            tag.set_text("{} s left\n{} s total".format(seconds, total), auto_refresh=False)
            refresh_pending = True

        if refresh_pending:
            try:
                tag.graphics.display.refresh()
                refresh_pending = False
            except RuntimeError:
                # Keep polling Button A while the display is busy.
                pass
        time.sleep(0.02)

    hardware.neopixels[3] = (0, 0, 0)

    # Ring before refreshing so the display cannot delay the alarm.
    for _ in range(3):
        hardware.play_tone(1568, 0.14)
        hardware.play_tone(2093, 0.25)
        time.sleep(0.12)
    tag.set_text("Tea ready!\n{} s total".format(total))


tag.set_text("Press A")
next_check = 0
while True:
    if hardware.button_a_pressed:
        steep()
        # A held button should only start one timer.
        while hardware.button_a_pressed:
            time.sleep(0.02)
    if check_elevators is not None and time.monotonic() >= next_check:
        next_check = time.monotonic() + CHECK_SECONDS
        check_elevators(tag.network, hardware.neopixels)
    time.sleep(0.02)
