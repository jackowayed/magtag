"""45-second tea timer for the Adafruit MagTag running CircuitPython."""

import subway
import json
import os
import sys
import math
import time

try:
    from elevators import check_elevators
except ImportError:
    check_elevators = None

CHECK_SECONDS = 30 * 60
STEEP_SECONDS = 45
UPDATE_SECONDS = 5
READY_SECONDS = 10


def add_elevator_label(tag):
    # The built-in font lacks emoji. Draw the tram and elevator in one bitmap.
    import displayio

    rows = (
        "   #####       #############",
        "    # #        #  #     #  #",
        "  #######      # ###    #  #",
        " #########     #  #    ### #",
        " #   #   #     #  #     #  #",
        " #   #   #     #############",
        " #   #   #     #     #     #",
        " #########     #  #  #  #  #",
        " # ##### #     #     #     #",
        " #########     # ### # ### #",
        "   #   #       #  #  #  #  #",
        "  #######      # # # # # # #",
        " #       #     #############",
    )
    bitmap = displayio.Bitmap(len(rows[0]), len(rows), 2)
    for y, row in enumerate(rows):
        for x, pixel in enumerate(row):
            if pixel == "#":
                bitmap[x, y] = 1
    colors = displayio.Palette(2)
    colors.make_transparent(0)
    colors[1] = 0x000000
    icon = displayio.TileGrid(bitmap, pixel_shader=colors, x=243, y=113)
    tag.graphics.display.root_group.append(icon)
    return icon


def shortcuts(tag, labels):
    if elevator_icon is not None:
        elevator_icon.hidden = len(labels) == 4
    for index, layer in enumerate((3, 5, 6, 7)):
        text = labels[index] if index < len(labels) else ""
        if index == 3 and len(labels) < 4 and check_elevators and elevator_icon is None:
            text = "🚊 🛗"
        tag.set_text(text, index=layer, auto_refresh=False)


elevator_icon = None


def setup_display(tag):
    tag.add_text(text_position=(148, 55), text_anchor_point=(0.5, 0.5), text_scale=3)
    tag.add_text(text_position=(148, 93), text_anchor_point=(0.5, 0.5), text_scale=1)
    tag.add_text(text_position=(148, 55), text_anchor_point=(0.5, 0.5), text_scale=1)
    tag.add_text(text_position=(39, 126), text_anchor_point=(0.5, 1.0), text_scale=1)
    tag.add_text(text_position=(185, 1), text_anchor_point=(0.5, 0), text_scale=1)
    for x in (112, 185, 257):
        tag.add_text(text_position=(x, 126), text_anchor_point=(0.5, 1.0), text_scale=1)
    global elevator_icon
    if check_elevators and sys.implementation.name == "circuitpython":
        elevator_icon = add_elevator_label(tag)


def show_idle(tag, status, auto_refresh=False, pm=None):
    label = "" if pm is None else "{} ppm".format(int(pm + 0.5))
    tag.set_text(label, index=4, auto_refresh=False)
    tag.set_text("", index=0, auto_refresh=False)
    tag.set_text("", index=1, auto_refresh=False)
    shortcuts(tag, ("{}s".format(STEEP_SECONDS), "Subway"))
    tag.set_text(status, index=2, auto_refresh=auto_refresh)


def minutes_seconds(seconds):
    return "{}:{:02d}".format(seconds // 60, seconds % 60)


def show_timer(tag, remaining, total):
    progress = "{} of {} elapsed".format(
        minutes_seconds(total - remaining), minutes_seconds(total)
    )
    tag.set_text(progress, index=1, auto_refresh=False)
    title = "{}s left".format(remaining) if remaining else "Tea ready!"
    tag.set_text(title, index=0, auto_refresh=False)


# Start time (seconds), pitch (Hz), duration (seconds).
CHIMES = ((0, 660, 1.8),)
BELL_LEVEL = 0.8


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
            self.output.duty_cycle = int(32768 * BELL_LEVEL * math.exp(-5 * age / duration))
        except Exception as error:
            print("Tea alarm failed:", error)
            self.stop()


def sleep_until_check(deadline, status, pm):
    # Monotonic time resets on deep sleep. Keep the deadline on the RTC.
    due = time.time() + int(deadline - time.monotonic())
    saved = json.dumps([due, status, pm]).encode("utf-8")
    memory = alarms.sleep_memory
    memory[:2] = len(saved).to_bytes(2, "little")
    memory[2:2 + len(saved)] = saved

    hardware.neopixel_disable = True
    hardware.deinit()
    alarms.exit_and_deep_sleep_until_alarms(
        alarms.time.TimeAlarm(monotonic_time=deadline),
        alarms.pin.PinAlarm(pin=board.BUTTON_A, value=False, pull=True),
        alarms.pin.PinAlarm(pin=board.BUTTON_B, value=False, pull=True),
        alarms.pin.PinAlarm(pin=board.BUTTON_D, value=False, pull=True),
    )


def restore_idle():
    memory = alarms.sleep_memory
    size = int.from_bytes(memory[:2], "little")
    due, status, pm = json.loads(bytes(memory[2:2 + size]).decode("utf-8"))
    remaining = max(0, min(CHECK_SECONDS, due - time.time()))
    return time.monotonic() + remaining, status, pm


def subway_mode(tag, status, previous):
    key = os.getenv("SF511_API_KEY")
    tag.set_text("", index=4, auto_refresh=False)
    tag.set_text("", index=2, auto_refresh=False)
    tag.set_text("Subway times", index=0, auto_refresh=False)
    tag.set_text("Choose a route", index=1, auto_refresh=False)
    shortcuts(tag, tuple(route[0] for route in subway.ROUTES))
    pending = True
    route = None
    end = time.monotonic() + 3600
    while True:
        now = time.monotonic()
        buttons = (hardware.button_a_pressed, hardware.button_b_pressed,
                   hardware.button_c_pressed, hardware.button_d_pressed)
        if now >= end or (route and buttons[0] and not previous[0]):
            return status, buttons
        if route is None:
            for i, down in enumerate(buttons):
                if down and not previous[i]:
                    route = subway.ROUTES[i]
                    next_arrival = next_elevator = now
                    end = now + 3600
                    shortcuts(tag, ("Home", "", "", ""))
                    tag.set_text(route[0] + "  /  " + route[3], index=1, auto_refresh=False)
                    break
        previous = buttons
        if route and now >= next_arrival:
            next_arrival += 30
            title = subway.arrivals(tag.network, route, key)
            tag.set_text(title, index=0, auto_refresh=False)
            pending = True
        elif route and check_elevators and now >= next_elevator:
            next_elevator += 120
            status = check_elevators(tag.network, hardware.neopixels) or "Muni elevator status unavailable"
            tag.set_text(status.split("\n")[0], index=4, auto_refresh=False)
            pending = True
        if pending:
            try:
                tag.graphics.display.refresh()
                pending = False
            except RuntimeError:
                pass
        time.sleep(0.02)


def run(tag, wake_a=False, wake_b=False):
    air_key = os.getenv("PURPLEAIR_API_KEY")
    if air_key:
        from air_quality import air_color, check_air
    pm = None
    finish = None
    ready_since = None
    was_pressed = False
    b_was_pressed = False
    d_was_pressed = False
    next_check = 0
    status = ""
    sleep_after = 0
    if wake_a or wake_b:
        next_check, status, pm = restore_idle()
    elif not (check_elevators or air_key):
        show_idle(tag, status, auto_refresh=True)
    refresh_pending = False

    while True:
        now = time.monotonic()
        pressed = hardware.button_a_pressed
        clicked = wake_a or (pressed and not was_pressed)
        wake_a = False
        was_pressed = pressed
        b_pressed = hardware.button_b_pressed
        d_pressed = hardware.button_d_pressed
        enter = wake_b or (b_pressed and not b_was_pressed)
        wake_b = False
        b_was_pressed = b_pressed
        if enter and not clicked and finish is None and ready_since is None:
            status, buttons = subway_mode(tag, status, (
                pressed, b_pressed, hardware.button_c_pressed, d_pressed
            ))
            was_pressed, b_was_pressed, _, d_was_pressed = buttons
            show_idle(tag, status, pm=pm)
            refresh_pending = True
            sleep_after = time.monotonic() + 10
            continue
        if check_elevators or air_key:
            if d_pressed and not d_was_pressed:
                next_check = now
            d_was_pressed = d_pressed

        if finish is not None and now >= finish:
            hardware.neopixels[3] = (0, 0, 0)
            ready_since = finish
            finish = None
            alarm = Alarm()
            show_timer(tag, 0, total)
            refresh_pending = True

        if ready_since is not None:
            if clicked or now >= ready_since + READY_SECONDS:
                alarm.stop()
                ready_since = None
                if not clicked:
                    show_idle(tag, status, pm=pm)
                    refresh_pending = True
            else:
                alarm.update(now - ready_since)

        if clicked:
            if finish is None:
                tag.set_text("", index=2, auto_refresh=False)
                tag.set_text("", index=4, auto_refresh=False)
                shortcuts(tag, ())
                total = STEEP_SECONDS
                finish = now + total
                displayed_seconds = None
            else:
                total += STEEP_SECONDS
                finish += STEEP_SECONDS

        if finish is not None:
            seconds = math.ceil((finish - now) / UPDATE_SECONDS) * UPDATE_SECONDS
            if seconds != displayed_seconds:
                displayed_seconds = seconds
                if seconds <= 5:
                    hardware.neopixels[3] = (255, 0, 0)
                elif seconds <= 15:
                    hardware.neopixels[3] = (255, 255, 0)
                else:
                    hardware.neopixels[3] = (0, 0, 0)
                show_timer(tag, seconds, total)
                refresh_pending = True

        if refresh_pending:
            try:
                tag.graphics.display.refresh()
                refresh_pending = False
            except RuntimeError:
                # Keep polling buttons while the display is busy.
                pass
        elif finish is None and ready_since is None:
            if (check_elevators or air_key) and now >= next_check:
                next_check = now + CHECK_SECONDS
                if check_elevators:
                    result = check_elevators(tag.network, hardware.neopixels)
                    status = result or "Muni elevator status unavailable"
                if air_key:
                    pm = check_air(tag.network, air_key)
                    hardware.neopixels[1] = air_color(pm)
                show_idle(tag, status, pm=pm)
                refresh_pending = True
                sleep_after = time.monotonic() + 10
            elif (sys.implementation.name == "circuitpython" and next_check > now + 1
                  and now >= sleep_after and not pressed and not b_pressed and not d_was_pressed
                  and not tag.graphics.display.busy):
                sleep_until_check(next_check, status, pm)
        time.sleep(0.02)


if sys.implementation.name == "circuitpython":
    import alarm as alarms
    import board
    import pwmio
    from adafruit_magtag.magtag import MagTag

    tag = MagTag()
    hardware = tag.peripherals
    hardware.neopixel_disable = False
    hardware.neopixels.brightness = 0.1
    setup_display(tag)
    wake_pin = getattr(alarms.wake_alarm, "pin", None)
    run(tag, wake_a=wake_pin == board.BUTTON_A, wake_b=wake_pin == board.BUTTON_B)
