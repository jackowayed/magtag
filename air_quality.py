"""Hayes Valley outdoor PM2.5 from PurpleAir."""

SENSORS = ("hickory air", "western soma", "alamosquare", "lh webster", "alamo square, sf")
MAX_AGE = 30 * 60
AREA = (
    "https://api.purpleair.com/v1/sensors"
    "?nwlat=37.79&nwlng=-122.45&selat=37.76&selng=-122.40&location_type=0"
)
DISCOVERY = AREA + "&fields=sensor_index,name&max_age=86400"


def discover(payload):
    fields = payload["fields"]
    name = fields.index("name")
    index = fields.index("sensor_index")
    return [row[index] for row in payload["data"]
            if (row[name] or "").strip().lower() in SENSORS
            and type(row[index]) is int and row[index] > 0]


def read_air(fetch, cache, now):
    # Resolve names once a day, including stations temporarily offline.
    if not cache or not 0 < cache[0] - now <= 86400:
        ids = discover(fetch(DISCOVERY))
        cache[:] = [now + (86400 if ids else MAX_AGE), ids]
    ids = cache[1]
    if not ids:
        return None  # Never send an empty show_only filter.
    url = AREA + "&fields=last_seen,pm2.5&max_age={}&show_only={}".format(
        MAX_AGE, ",".join(str(i) for i in ids))
    return median_pm25(fetch(url))


def median_pm25(payload):
    # Use the server clock since the MagTag may have no synchronized RTC.
    now = payload["time_stamp"]
    fields = payload["fields"]
    readings = []
    for row in payload["data"]:
        sensor = dict(zip(fields, row))
        seen = sensor.get("last_seen")
        pm = sensor.get("pm2.5")
        if (isinstance(seen, (int, float)) and 0 <= now - seen <= MAX_AGE
                and type(pm) in (int, float) and 0 <= pm < float("inf")):
            readings.append(pm)
    if readings:
        readings.sort()
        middle = len(readings) // 2
        return (readings[middle] + readings[(len(readings) - 1) // 2]) / 2


def air_color(pm):
    if pm is None:
        return (0, 0, 0)
    # US EPA PM2.5 category breakpoints in micrograms per cubic meter.
    for threshold, color in (
        (9.1, (0, 255, 0)),
        (35.5, (255, 255, 0)),
        (55.5, (255, 126, 0)),
        (125.5, (255, 0, 0)),
        (225.5, (143, 63, 151)),
    ):
        if pm < threshold:
            return color
    return (126, 0, 35)


def check_air(network, key, cache=None):
    import time

    def fetch(url):
        with network.fetch(url, headers={"X-API-Key": key}, timeout=10) as response:
            if response.status_code != 200:
                raise RuntimeError("HTTP {}".format(response.status_code))
            return response.json()

    try:
        return read_air(fetch, cache if cache is not None else [], time.time())
    except Exception as error:
        print("Air quality check failed:", error)
        return None
