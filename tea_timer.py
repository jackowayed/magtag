"""45-second tea timer for the Adafruit MagTag running CircuitPython."""

import pwmio
import board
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
tag.add_text(text_position=(148, 55), text_anchor_point=(0.5, 0.5), text_scale=3)
tag.add_text(text_position=(148, 78), text_anchor_point=(0.5, 0.5), text_scale=1)


def minutes_seconds(seconds):
    return "{}:{:02d}".format(seconds // 60, seconds % 60)


def show_timer(remaining, total):
    progress = "{} of {} elapsed".format(
        minutes_seconds(total - remaining), minutes_seconds(total)
    )
    tag.set_text(progress, index=1, auto_refresh=False)
    title = "{}s left".format(remaining) if remaining else "Tea ready!"
    # During countdown the polling loop retries busy display refreshes.
    tag.set_text(title, index=0, auto_refresh=remaining == 0)


# Start time, pitch and duration in seconds/Hz. Leave gaps between strikes.
CHIMES = ((0, 660, 1.8), (2.45, 988, 0.45), (2.96, 740, 0.9))


class Alarm:
    def __init__(self):
        self.output = None
        self.note = 0

    def silence(self):
        if self.output is not None:
            output = self.output
            self.output = None
            try:
                output.deinit()
                hardware.speaker_disable = True
            except Exception as error:
                print("Speaker shutdown failed:", error)

    def stop(self):
        self.note = len(CHIMES)
        self.silence()

    def update(self, elapsed):
        if self.note >= len(CHIMES):
            return
        try:
            start, pitch, duration = CHIMES[self.note]
            age = elapsed - start
            if age < 0:
                return
            if age >= duration:
                self.silence()
                self.note += 1
                return
            if self.output is None:
                self.output = pwmio.PWMOut(board.SPEAKER, frequency=pitch, duty_cycle=0)
                hardware.speaker_disable = False
            self.output.duty_cycle = int(32768 * math.exp(-5 * age / duration))
        except Exception as error:
            print("Tea alarm failed:", error)
            self.stop()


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
            show_timer(seconds, total)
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
    alarm = Alarm()
    while alarm.note < len(CHIMES):
        alarm.update(time.monotonic() - (start + total))
        time.sleep(0.02)
    show_timer(0, total)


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
