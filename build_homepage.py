"""Build a standalone HTML snapshot of the MagTag idle screen."""

import argparse
import json
import os
import time
from html import escape
from pathlib import Path
from urllib.request import Request, urlopen

import tea_timer
from air_quality import air_color, read_air
from elevators import STATUS_URL, outage_text, station_color


class PreviewTag:
    """Capture MagTag text layers. A snapshot only needs their final state."""

    def __init__(self):
        self.styles = []
        self.labels = []

    def add_text(self, *, text_position, text_anchor_point, text_scale):
        x, y = text_position
        ax, ay = text_anchor_point
        self.styles.append(
            f"left: {x}px; top: {y}px; "
            f"transform: translate({-100*ax:g}%, {-100*ay:g}%); "
            f"font-size: {10*text_scale}px;"
        )
        self.labels.append("")

    def set_text(self, text, *, index, auto_refresh):
        self.labels[index] = text

    def html(self):
        return "\n".join(
            f'<pre style="{style}">{escape(label)}</pre>'
            for style, label in zip(self.styles, self.labels) if label
        )


def render(status, muni_color=None, pm=None):
    tag = PreviewTag()
    tea_timer.setup_display(tag)
    tea_timer.show_idle(tag, status, pm=pm)
    # NeoPixel indices run right to left when facing the display.
    pixels = [muni_color, air_color(pm) if pm is not None else None, None, None]
    leds = []
    for index in reversed(range(len(pixels))):
        color = pixels[index]
        style = f' style="--light: rgb{color}"' if color else ""
        leds.append(f'<span class="led"{style}>LED {index}</span>')
    buttons = "".join(f'<span class="key">{letter}</span>' for letter in "ABCD")
    return f"""<!doctype html>
<html lang="en">
<meta charset="utf-8">
<title>MagTag homepage</title>
<style>
body {{ margin: 0; min-height: 100vh; display: grid; place-items: center; background: #e9edee; }}
.board {{ padding: 0 20px; background: #24282c; color: #eff3f4; border-radius: 12px;
          font: bold 10px monospace; box-shadow: 0 3px #101418, 0 12px 24px #17202733; }}
.row {{ height: 48px; display: grid; grid-template-columns: repeat(4, 1fr); place-items: center;
        padding: 0 2px; }}
.led {{ text-align: center; }}
.led::before {{ content: ""; display: block; margin: 0 auto 4px; width: 13px; height: 13px;
                border: 2px solid #eeeade; border-radius: 3px; background: var(--light, #777d80);
                box-shadow: 0 0 11px var(--light, transparent); }}
.key {{ width: 28px; text-align: center; line-height: 23px; border-radius: 5px;
        background: linear-gradient(#454b50, #17191c); box-shadow: 0 2px 0 2px #090b0c;
        outline: 2px solid #a5aaac; font-size: 12px; }}
main {{ position: relative; width: 296px; height: 128px; background: white;
        color: black; font: 10px/14px monospace; overflow: hidden; }}
pre {{ position: absolute; width: max-content; margin: 0; font: inherit; line-height: 1.4; }}
</style>
<div class="board">
<div class="row">{"".join(leds)}</div>
<main>{tag.html()}</main>
<div class="row" role="group" aria-label="Buttons">{buttons}</div>
</div>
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
        color = station_color(html)
        status = outage_text(html)
        pm = None
        key = os.getenv("PURPLEAIR_API_KEY")
        if key and not args.source:
            def fetch(url):
                request = Request(url, headers={"X-API-Key": key})
                with urlopen(request, timeout=10) as response:
                    return json.load(response)

            try:
                pm = read_air(fetch, [], time.time())
            except (OSError, ValueError, KeyError, TypeError) as error:
                print("Air quality unavailable:", error)
        args.output.write_text(render(status, color, pm), encoding="utf-8")
    except (OSError, ValueError, IndexError) as error:
        parser.error(str(error))
    print(f"Wrote {args.output}")


if __name__ == "__main__":
    main()
