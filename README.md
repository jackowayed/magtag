# MagTag tea timer

Press the leftmost button (A) to start a 45-second steep. Each additional press of A before the timer finishes adds 45 seconds to the remaining time. Holding A counts as one press. The e-ink display counts down in five-second steps. A smaller line below the countdown shows elapsed and total time, including added time (for example, `1:10 of 1:30 elapsed`). It stays visible when the tea is ready. The leftmost LED runs at 10% brightness and turns yellow with 15 seconds left and red for the final five seconds, then the speaker plays a single soft, fading Zen bell.

At zero, **Tea ready!** stays up for 10 seconds before returning to the idle screen with a small **45s** above button A. Press A during those 10 seconds to silence the chime and immediately start a fresh 45-second steep.

Install [CircuitPython for the MagTag](https://circuitpython.org/board/adafruit_magtag_2.9_grayscale/) and connect with a USB data cable. Install `adafruit_magtag` and its dependencies in `CIRCUITPY/lib` (for example, run `circup install adafruit_magtag` on your computer).

Back up any existing `air_quality.py`, `code.py`, `tea_timer.py`, and `elevators.py`. On macOS, run `./deploy.sh` from this repository to copy all four files to `/Volumes/CIRCUITPY`. To deploy manually, copy `elevators.py`, `air_quality.py`, and `tea_timer.py` to the root of `CIRCUITPY`, then copy `code.py` there last. CircuitPython runs `code.py` on every reset or power-up. It imports `tea_timer`, which displays **Press A**.

## Deep sleep

After a combined check, the MagTag shows the LEDs for ten seconds, waits for
the e-ink refresh and button release, then turns the LEDs off and enters deep
sleep until the next check. The idle screen remains visible. A wakes the
device and starts tea without resetting the check schedule. D wakes it and
refreshes both services. A check due during tea waits until the ready screen
finishes. CircuitPython may simulate sleep over USB, so test power use on battery.

## Optional Muni Metro accessibility

The deploy script includes elevator checks. For the tea timer alone, remove `elevators.py` from the drive after deployment. For elevator checks, set Wi-Fi credentials in `CIRCUITPY/settings.toml` on the device.

```toml
CIRCUITPY_WIFI_SSID = "your network"
CIRCUITPY_WIFI_PASSWORD = "your password"
```

The MagTag checks [SFMTA station accessibility](https://www.sfmta.com/travel-updates/muni-metro-elevator-status) at startup and every 30 minutes. The rightmost LED runs at 10% brightness while awake. Red means Van Ness is inaccessible, yellow means another station is inaccessible while Van Ness is accessible, and green means all stations are accessible. The tea warning uses the leftmost LED.

Press the rightmost button (D), labeled 🚊 🛗, to request a fresh check. Holding D requests just one check. A check due during a steep waits until the timer and the tea-ready screen finish. Button presses may be missed during a network request. Failed checks log to the serial console. The elevator LED starts off on each wake until the first successful check.

The idle screen lists up to three out-of-service elevators by station and location, with a total if more are out. The list and total skip Powell’s long-closed Hallidie Plaza street elevator because Market & Ellis also provides street access. A green LED can appear alongside outages when every station still has an accessible route. If a check fails, the screen says the status is unavailable. The countdown replaces the list during a steep.

## Optional Hayes Valley air quality

Set the Wi-Fi credentials above and add `PURPLEAIR_API_KEY = "your read key"`
to the device’s `settings.toml`. Obtain a read key from [PurpleAir](https://develop.purpleair.com/).
Checks use API points at startup and every 30 minutes alongside the elevator check, including manual D refreshes. Without a key,
air checks are disabled. Set the same environment variable for a live homepage
build to include the air snapshot.

At startup and once a day the MagTag looks up outdoor sensor names and IDs
in the area, including stations active in the past 24 hours. It keeps the
matching IDs in sleep memory. Each reading requests only `last_seen` and
`pm2.5` for those IDs using `show_only`. If no names match, it skips the
reading and retries discovery after 30 minutes. A station missing from a
partial list can rejoin at the next daily lookup or after a reset.
Each live homepage build with a key performs its own lookup before reading.

LED 1 (third from the left) shows the median current PM2.5 concentration from
Hickory Air, Western Soma, Alamosquare, LH Webster, and Alamo Square, SF.
The e-ink label uses `ppm` as a custom suffix. The number is the raw median
in µg/m³. It is not a parts-per-million measurement or conversion.
Only nearby outdoor sensors reporting within 30 minutes count. The LED turns
off on a failed check or when no readings qualify. Colors follow US EPA PM2.5
breakpoints for a quick indication, not a daily AQI measurement. Green means
good, yellow moderate, orange unhealthy for sensitive groups, red unhealthy,
purple very unhealthy, and maroon hazardous.

## Homepage preview

Run `python3 build_homepage.py` from the repository and open `homepage.html`
in a browser. The script fetches Muni elevator status once and renders the
296 × 128 idle screen with the **45s** and **🚊 🛗** labels. Run it again to refresh the
snapshot. It uses only the Python 3 standard library and approximates the
device font with browser monospace.

For an offline build, save the [SFMTA elevator feed](https://www.sfmta.com/elevator-status/elevatorstatus.php?src=prod)
as HTML and run `python3 build_homepage.py --source feed.html -o preview.html`.
If the fetch or status parsing fails, the script exits with an error and
leaves any previous snapshot in place.

The preview runs the same `setup_display()` and `show_idle()` functions in
`tea_timer.py` as the device. Edit those functions to change both displays.
`PreviewTag` translates MagTag text calls into HTML and ignores refresh timing.
Run `python3 -m unittest` to check the preview offline.

The frame shows approximate hardware positions from the front. LEDs run
from 3 to 0 across the top, with LED 0 showing Muni accessibility. Buttons
A through D below the display are visual guides only.

GitHub Actions runs the tests and builds the homepage on pull requests and
pushes to `main`. Only successful builds from `main` publish to GitHub Pages.
The Muni snapshot stays fixed between deployments. To refresh it manually,
choose **Actions → Homepage → Run workflow** on `main`. If Pages needs
initial setup, choose **GitHub Actions** as the source in **Settings → Pages**.
