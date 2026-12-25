"""Build a standalone HTML snapshot of the MagTag idle screen."""

import argparse
from html import escape
from pathlib import Path
from urllib.request import urlopen

import tea_timer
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


def render(status):
    tag = PreviewTag()
    tea_timer.setup_display(tag)
    tea_timer.show_idle(tag, status)
    return f"""<!doctype html>
<html lang="en">
<meta charset="utf-8">
<title>MagTag homepage</title>
<style>
body {{ margin: 0; min-height: 100vh; display: grid; place-items: center; background: #ddd; }}
main {{ position: relative; width: 296px; height: 128px; background: white;
        color: black; font: 10px/14px monospace; overflow: hidden; }}
pre {{ position: absolute; width: max-content; margin: 0; font: inherit; line-height: 1.4; }}
</style>
<main>{tag.html()}</main>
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
