"""Muni Metro station accessibility for the MagTag."""

# Embedded station list on sfmta.com/travel-updates/muni-metro-elevator-status
STATUS_URL = "https://www.sfmta.com/elevator-status/elevatorstatus.php?src=prod"
CHECK_SECONDS = 30 * 60
RED = (255, 0, 0)
YELLOW = (255, 255, 0)
GREEN = (0, 255, 0)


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


def outage_text(html):
    # Walk one table at a time to avoid copying the full page on the MagTag.
    outages = []
    count = 0
    start = html.find("<h3 ")
    while start >= 0:
        end = html.index("</tbody>", start)
        table = html[start:end]
        station = table.split("</h3>")[0].split(">")[-1].split(" Station")[0]
        station = station.split(" / ")[0].split(" - ")[0]
        rows = table.split("<tbody>")[1].split("</tr>")
        if len(rows) < 2:
            raise ValueError("Missing elevator rows")
        for row in rows[:-1]:
            cells = row.split("</td>")
            status = cells[1].split("</span>")[-1].strip().lower()
            if status == "in service":
                continue
            if status != "out of service":
                raise ValueError("Unknown elevator status")
            name = cells[0].split("</b>")[1].strip().replace("&amp;", "&")
            if station == "Powell" and name == "Hallidie Plaza - Street Elevator":
                continue
            name = name.replace(" Elevator", "").replace(" elevator", "")
            name = name.replace(" access", "").replace(" - ", " ")
            name = name.replace("Eastbound", "EB").replace("Westbound", "WB")
            outages.append("{}: {}".format(station, name)[:47])
        count += 1
        start = html.find("<h3 ", end)
    if count != html.split("</ul>")[0].count("</li>"):
        raise ValueError("Incomplete elevator details")
    if not outages:
        return "All Muni elevators in service"
    heading = "Muni elevators out"
    if len(outages) > 3:
        heading += " (3 of {})".format(len(outages))
    return "\n".join([heading] + outages[:3])


def check_elevators(network, pixels):
    try:
        with network.fetch(STATUS_URL, timeout=10) as response:
            if response.status_code != 200:
                raise RuntimeError("HTTP {}".format(response.status_code))
            html = response.text
            pixels[0] = station_color(html)
            return outage_text(html)
    except Exception as error:
        # Preserve the last confirmed color and keep the tea timer available.
        print("Elevator check failed:", error)
