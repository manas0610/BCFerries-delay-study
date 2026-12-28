"""Turn the raw snapshots into data/sailings.csv, one row per sailing."""
import csv
import gzip
import json
from datetime import datetime
from pathlib import Path

DATA = Path(__file__).parent / "data"
FIELDS = ["service_date", "vessel", "route", "scheduled", "actual_departure",
          "actual_arrival", "status", "delay_min", "late_over_10",
          "last_known_fill", "previous_route", "previous_delay_min",
          "last_seen_utc"]


def clock(text):
    return datetime.strptime(text.strip().upper(), "%I:%M %p")


def delay_minutes(scheduled, actual):
    if not scheduled or not actual:
        return None
    minutes = round((clock(actual) - clock(scheduled)).total_seconds() / 60)
    # A gap of over 12 hours means the departure crossed midnight.
    if minutes < -720:
        minutes += 1440
    elif minutes > 720:
        minutes -= 1440
    return minutes


def build(raw):
    sailings = {}
    for path in sorted(raw.glob("*/*.json.gz")):
        record = json.loads(gzip.decompress(path.read_bytes()))
        for route in record["payload"]["routes"]:
            for item in route.get("sailings") or []:
                scheduled = item.get("scheduledTime") or item.get("time")
                date = item.get("serviceDate")
                if not scheduled or not date:
                    continue
                row = sailings.setdefault((route["routeCode"], date, scheduled), {
                    "service_date": date, "route": route["routeCode"],
                    "scheduled": scheduled})
                # Later snapshots win, but a blank never erases a known value.
                for column, key in [("vessel", "vesselName"),
                                    ("actual_departure", "actualDepartureTime"),
                                    ("actual_arrival", "actualArrivalTime"),
                                    ("status", "sailingStatus")]:
                    if item.get(key):
                        row[column] = item[key]
                # Without this flag, a fill of 0 means "unknown", not "empty".
                if item.get("capacityKnown"):
                    row["last_known_fill"] = item.get("fill")
                row["last_seen_utc"] = record["collected_at"]

    rows = sorted(sailings.values(), key=lambda r: (
        r["service_date"], r.get("vessel", ""), clock(r["scheduled"])))
    previous = None
    for row in rows:
        row["delay_min"] = delay_minutes(row["scheduled"], row.get("actual_departure"))
        if row["delay_min"] is not None:
            row["late_over_10"] = int(row["delay_min"] > 10)
        if (previous and row.get("vessel")
                and previous.get("vessel") == row["vessel"]
                and previous["service_date"] == row["service_date"]):
            row["previous_route"] = previous["route"]
            row["previous_delay_min"] = previous["delay_min"]
        previous = row
    return rows


if __name__ == "__main__":
    result = build(DATA / "raw")
    with open(DATA / "sailings.csv", "w", newline="") as handle:
        writer = csv.DictWriter(handle, FIELDS)
        writer.writeheader()
        writer.writerows(result)
    print(f"wrote {len(result)} sailings to data/sailings.csv")
