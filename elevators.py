"""Muni Metro station accessibility for the MagTag."""

# Embedded station list on sfmta.com/travel-updates/muni-metro-elevator-status
STATUS_URL = "https://www.sfmta.com/elevator-status/elevatorstatus.php?src=prod"
CHECK_SECONDS = 30 * 60
# The strip runs at 30% for the tea timer. One third intensity gives 10%.
RED = (85, 0, 0)
YELLOW = (85, 85, 0)
GREEN = (0, 85, 0)


def station_color(html):
    # Individual elevator outages below the summary may leave a station accessible.
    summary, end, _ = html.partition("</ul>")
    if not end:
        raise ValueError("Missing station summary")

    stations = set()
    color = GREEN
    for row in summary.split("</li>"):
        if "<li" not in row:
            continue
        station = row.split("</a>")[0].split(">")[-1].strip()
        status = row.split("</span>")[-1].strip().lower()
        if not station.endswith(" Station") or station in stations:
            raise ValueError("Invalid station entry")
        stations.add(station)
        if status in ("inaccessible", "not accessible"):
            if station == "Van Ness Station":
                color = RED
            elif color != RED:
                color = YELLOW
        elif status != "accessible":
            raise ValueError("Unknown station status")

    if len(stations) < 11 or "Van Ness Station" not in stations:
        raise ValueError("Incomplete station summary")
    return color


def check_elevators(network, pixels):
    try:
        with network.fetch(STATUS_URL, timeout=10) as response:
            if response.status_code != 200:
                raise RuntimeError("HTTP {}".format(response.status_code))
            pixels[0] = station_color(response.text)
    except Exception as error:
        # Preserve the last confirmed color and keep the tea timer available.
        print("Elevator check failed:", error)
