"""Van Ness departures from the 511 SF Bay Stop Monitoring feed."""

import json

# Menu label, LineRef, public stop code, location (A through D).
ROUTES = (
    ("49 NB", "49", "18088", "Market & Van Ness"),
    ("49 SB", "49", "18105", "Market & Van Ness"),
    ("J OUT", "J", "16996", "Van Ness Station"),
    ("6 OUT", "6", "15013", "Hayes & Van Ness"),
)
URL = ("https://api.511.org/transit/StopMonitoring?agency=SF"
       "&stopcode={}&format=json&api_key={}")


def utc_seconds(timestamp):
    # The feed supplies UTC timestamps, even when the device RTC isn't set.
    if not timestamp.endswith(("Z", "+00:00")):
        raise ValueError("Expected UTC")
    return int(timestamp[11:13]) * 3600 + int(timestamp[14:16]) * 60 + int(timestamp[17:19])


def prediction_text(data, line):
    service = data["ServiceDelivery"]
    delivery = service["StopMonitoringDelivery"]
    if delivery.get("ErrorCondition"):
        raise ValueError("Stop monitoring unavailable")
    now = utc_seconds(service.get("ResponseTimestamp") or delivery["ResponseTimestamp"])
    minutes = []
    for visit in delivery["MonitoredStopVisit"]:
        journey = visit["MonitoredVehicleJourney"]
        if str(journey["LineRef"]) != line:
            continue
        call = journey["MonitoredCall"]
        eta = call.get("ExpectedArrivalTime") or call.get("ExpectedDepartureTime")
        if eta:
            # Wrap over UTC midnight and ignore old predictions.
            delta = (utc_seconds(eta) - now + 43200) % 86400 - 43200
            if delta >= -30:
                minutes.append(max(0, (delta + 29) // 60))
    if not minutes:
        return "No arrivals"
    minutes.sort()
    return ", ".join(str(m) for m in minutes[:3]) + " min"


def arrivals(network, route, key):
    if not key:
        return "Set SF511 key"
    try:
        with network.fetch(URL.format(route[2], key), timeout=10) as response:
            if response.status_code == 429:
                return "Rate limited"
            if response.status_code != 200:
                raise RuntimeError(response.status_code)
            data = json.loads(response.text.lstrip("\ufeff"))
            return prediction_text(data, route[1])
    except Exception as error:
        # Network exceptions may contain the URL and API key.
        print("511 request failed", type(error).__name__)
        return "Unavailable"
