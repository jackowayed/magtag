"""Build a standalone HTML snapshot of the MagTag idle screen."""

import argparse
from html import escape
from pathlib import Path
from urllib.request import urlopen

from elevators import STATUS_URL, outage_text, station_color


def render(status):
    # Match the two idle text anchors in tea_timer.py on a 296 x 128 display.
    return f"""<!doctype html>
<html lang="en">
<meta charset="utf-8">
<title>MagTag homepage</title>
<style>
body {{ margin: 0; min-height: 100vh; display: grid; place-items: center; background: #ddd; }}
main {{ position: relative; width: 296px; height: 128px; background: white;
        color: black; font: 10px/14px monospace; overflow: hidden; }}
pre {{ position: absolute; top: 55px; left: 50%; transform: translate(-50%, -50%);
       margin: 0; font: inherit; }}
span {{ position: absolute; left: 0; bottom: 2px; }}
</style>
<main><pre>{escape(status)}</pre><span>45s</span></main>
</html>
"""


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, help="saved SFMTA elevator status HTML")
    parser.add_argument("-o", "--output", type=Path, default=Path("homepage.html"))
    args = parser.parse_args()
    try:
        if args.source:
            html = args.source.read_text(encoding="utf-8")
        else:
            with urlopen(STATUS_URL, timeout=10) as response:
                html = response.read().decode("utf-8")
        station_color(html)  # Validate the station summary before reporting all clear.
        status = outage_text(html)
        args.output.write_text(render(status), encoding="utf-8")
    except (OSError, ValueError, IndexError) as error:
        parser.error(str(error))
    print(f"Wrote {args.output}")


if __name__ == "__main__":
    main()
