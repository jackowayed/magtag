# MagTag tea timer

Press the leftmost button (A) to start a 45-second steep. Each additional press of A before the timer finishes adds 45 seconds to the remaining time. Holding A counts as one press. The e-ink display counts down in five-second steps. One LED turns red for the final five seconds, then the speaker rings three times.

Install CircuitPython on the Adafruit MagTag, put `adafruit_magtag` and its dependencies in `CIRCUITPY/lib`, and copy `code.py` to the root of `CIRCUITPY`.

## Muni Metro accessibility

Copy `elevators.py` alongside `code.py`. Set Wi-Fi credentials in `CIRCUITPY/settings.toml` on the device.

```toml
CIRCUITPY_WIFI_SSID = "your network"
CIRCUITPY_WIFI_PASSWORD = "your password"
```

The MagTag checks [SFMTA station accessibility](https://www.sfmta.com/travel-updates/muni-metro-elevator-status) at startup and every 30 minutes. The rightmost LED stays at 10% brightness. Red means Van Ness is inaccessible, yellow means another station is inaccessible while Van Ness is accessible, and green means all stations are accessible. The tea warning uses the leftmost LED.

A check due during a steep waits until the timer finishes. Button presses may be missed during a network request. Failed checks log to the serial console and leave the last color unchanged. The LED starts off until the first successful check.
