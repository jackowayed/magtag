"""Hayes Valley outdoor PM2.5 from PurpleAir."""

SENSORS = ("hickory air", "western soma", "alamosquare", "lh webster", "alamo square, sf")
MAX_AGE = 30 * 60
URL = (
    "https://api.purpleair.com/v1/sensors"
    "?fields=name,location_type,last_seen,pm2.5"
    "&nwlat=37.79&nwlng=-122.45&selat=37.76&selng=-122.40"
    "&location_type=0&max_age={}".format(MAX_AGE)
)


def median_pm25(payload):
    # Use the server clock since the MagTag may have no synchronized RTC.
    now = payload["time_stamp"]
    fields = payload["fields"]
    readings = []
    for row in payload["data"]:
        sensor = dict(zip(fields, row))
        name = sensor.get("name") or ""
        seen = sensor.get("last_seen")
        pm = sensor.get("pm2.5")
        if (name.strip().lower() in SENSORS
                and sensor.get("location_type") == 0
                and isinstance(seen, (int, float)) and 0 <= now - seen <= MAX_AGE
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


def check_air(network, key):
    try:
        with network.fetch(URL, headers={"X-API-Key": key}, timeout=10) as response:
            if response.status_code != 200:
                raise RuntimeError("HTTP {}".format(response.status_code))
            return air_color(median_pm25(response.json()))
    except Exception as error:
        print("Air quality check failed:", error)
        return air_color(None)
