"""Hayes Valley outdoor PM2.5 from PurpleAir."""

# Alamosquare, Hickory Air, Western SoMa (Outside)
SENSOR_IDS = "19153,51301,19657"
URL = (
    "https://api.purpleair.com/v1/sensors"
    "?fields=pm2.5&location_type=0&max_age=1800&show_only={}"
    .format(SENSOR_IDS)
)


def median_pm25(payload):
    fields = payload["fields"]
    readings = []
    for row in payload["data"]:
        sensor = dict(zip(fields, row))
        pm = sensor.get("pm2.5")
        if type(pm) in (int, float) and 0 <= pm < float("inf"):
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
            return median_pm25(response.json())
    except Exception as error:
        print("Air quality check failed:", error)
        return None
