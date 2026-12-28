"""Save one timestamped copy of the BC Ferries API response.

Data: https://bcferriesapi.ca (unofficial, by Sam Pratt). Standard library only.
"""
import gzip
import json
import sys
import time
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

URL = "https://bcferriesapi.ca/v2/capacity/"
RAW = Path(__file__).parent / "data" / "raw"


def fetch(url=URL, attempts=3):
    for attempt in range(1, attempts + 1):
        try:
            request = urllib.request.Request(
                url, headers={"User-Agent": "ferry-delay-study/1.0"})
            with urllib.request.urlopen(request, timeout=30) as response:
                payload = json.load(response)
            # When it has no data, the API returns a plain string, not an object.
            if not isinstance(payload, dict) or not payload.get("routes"):
                raise ValueError(f"no route data: {str(payload)[:100]}")
            return payload
        except (OSError, ValueError) as error:
            print(f"attempt {attempt} failed: {error}", file=sys.stderr)
            if attempt == attempts:
                raise
            time.sleep(10 * attempt)


def save(payload, now=None, root=RAW):
    now = now or datetime.now(timezone.utc)
    path = root / now.strftime("%Y-%m-%d") / now.strftime("%H%M%SZ.json.gz")
    path.parent.mkdir(parents=True, exist_ok=True)
    record = {"collected_at": now.isoformat(), "payload": payload}
    path.write_bytes(gzip.compress(json.dumps(record).encode(), mtime=0))
    return path


if __name__ == "__main__":
    data = fetch()
    count = sum(len(route.get("sailings") or []) for route in data["routes"])
    print(f"saved {count} sailings to {save(data)}")
