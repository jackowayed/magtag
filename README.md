# MagTag tea timer

Press the leftmost button (A) to start a 45-second steep. Each additional press of A before the timer finishes adds 45 seconds to the remaining time. Holding A counts as one press. The e-ink display counts down in five-second steps. A smaller line below the countdown shows elapsed and total time, including added time (for example, `1:10 of 1:30 elapsed`). It stays visible when the tea is ready. The leftmost LED runs at 10% brightness and turns yellow with 15 seconds left and red for the final five seconds, then the speaker plays a single soft, fading Zen bell.

At zero, **Tea ready!** stays up for 10 seconds before returning to the idle screen with a small **45s** above button A. Press A during those 10 seconds to silence the chime and immediately start a fresh 45-second steep.

Install [CircuitPython for the MagTag](https://circuitpython.org/board/adafruit_magtag_2.9_grayscale/) and connect with a USB data cable. Install `adafruit_magtag` and its dependencies in `CIRCUITPY/lib` (for example, run `circup install adafruit_magtag` on your computer).

Back up any existing `subway.py`, `air_quality.py`, `code.py`, `tea_timer.py`, and `elevators.py`. On macOS, run `./deploy.sh` from this repository to copy all five files to `/Volumes/CIRCUITPY`. To deploy manually, copy `subway.py`, `elevators.py`, `air_quality.py`, and `tea_timer.py` to the root of `CIRCUITPY`, then copy `code.py` there last. CircuitPython runs `code.py` on every reset or power-up. It imports `tea_timer`, which displays the homepage.

## Subway times

Press **B** on the homepage, release it, then press a route button.

| Button | Route | Stop |
| --- | --- | --- |
| A | 49 northbound | South Van Ness & Market (18088) |
| B | 49 southbound | Van Ness & Market (18105) |
| C | J outbound | Van Ness Station (16996) |
| D | 6 outbound | Hayes & Van Ness (15013) |

Set the Wi-Fi credentials below and add `SF511_API_KEY = "your token"` to
`CIRCUITPY/settings.toml`. [511 Open Data](https://511.org/open-data/transit)
defaults to 60 requests per hour. Request a quota of at least 120 per hour
for a full session. The screen reports missing keys and rate limits.

After selection, the MagTag shows up to three predictions in minutes
(0 means due). It checks the selected stop immediately and every 30 seconds,
and updates the elevator summary and LED immediately and every two minutes
when elevators.py is installed. Press **A** on the arrivals screen to return
home early. Network calls can delay button detection. The display returns
home after an hour, including if the menu is left open without a selection.

## Deep sleep

After a combined check, the MagTag shows the LEDs for ten seconds, waits for
the e-ink refresh and button release, then turns the LEDs off and enters deep
sleep until the next check. The idle screen remains visible. A wakes the
device and starts tea without resetting the check schedule. B wakes it into the subway menu. D wakes it and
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

Each MagTag check or live homepage build with a key makes one PurpleAir
request for `pm2.5` using three fixed sensor IDs.
LED 1 (third from the left) shows the median PM2.5 concentration from
Alamosquare (`19153`), Hickory Air (`51301`), and Western SoMa (Outside) (`19657`).
The e-ink label uses `ppm` as a custom suffix. The display rounds the median
to the nearest whole µg/m³. It is not a parts-per-million measurement or conversion.
PurpleAir filters for outdoor sensors updated within the last 30 minutes. The LED turns
off on a failed check or when no readings qualify. The LED uses the unrounded
median at 10% brightness. It stays off below 80, turns yellow at 80, orange
at 100, red at 150 through 200 inclusive, and purple above 200.

## Homepage preview

Run `python3 build_homepage.py` from the repository and open `homepage.html`
in a browser. The script fetches Muni elevator status once and renders the
296 × 128 idle screen with the **45s**, **Subway**, and **🚊 🛗** labels. Run it again to refresh the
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
