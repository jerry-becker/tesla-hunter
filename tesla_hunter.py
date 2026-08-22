import requests
import json
import os
from datetime import datetime

ZIP = "37075"  # your zip
RANGE = 100
MODELS = ["m3", "my", "ms", "mx"]
SEEN_FILE = "seen_vins.json"

TARGET_CODES = {
    "APPF": "Full Self-Driving Capability",
    "APPB": "Enhanced Autopilot",
    "BP02": "Acceleration Boost",
    "SC01": "Transferable Free Supercharging",
}

def load_seen():
    if os.path.exists(SEEN_FILE):
        with open(SEEN_FILE) as f:
            return set(json.load(f))
    return set()

def save_seen(vins):
    with open(SEEN_FILE, "w") as f:
        json.dump(list(vins), f)

def fetch_model(model):
    url = "https://www.tesla.com/inventory/api/v4/inventory-results"
    query = {
        "query": {
            "model": model,
            "condition": "used",
            "options": {},
            "arrangeby": "Price",
            "order": "asc",
            "market": "US",
            "language": "en",
            "super_region": "north america",
            "zip": ZIP,
            "range": RANGE,
        },
        "offset": 0,
        "count": 100,
        "outsideOffset": 0,
        "outsideSearch": False,
    }
    resp = requests.get(url, params={"query": json.dumps(query)}, timeout=15)
    resp.raise_for_status()
    return resp.json().get("results", [])

def check_codes(vehicle):
    codes = vehicle.get("OptionCodeList", "") or vehicle.get("OptionCodeSpecs", "")
    if isinstance(codes, list):
        codes = ",".join(str(c.get("code", "")) for c in codes)
    found = [label for code, label in TARGET_CODES.items() if code in codes]
    return found

def run():
    seen = load_seen()
    new_hits = []
    for model in MODELS:
        try:
            results = fetch_model(model)
        except Exception as e:
            print(f"Error fetching {model}: {e}")
            continue
        for v in results:
            vin = v.get("VIN")
            if not vin or vin in seen:
                continue
            hits = check_codes(v)
            if hits:
                new_hits.append({
                    "vin": vin,
                    "model": model,
                    "price": v.get("Price"),
                    "year": v.get("Year"),
                    "trim": v.get("TrimName"),
                    "features": hits,
                    "link": f"https://www.tesla.com/used/{vin}",
                })
            seen.add(vin)
    save_seen(seen)
    return new_hits

if __name__ == "__main__":
    hits = run()
    print(json.dumps(hits, indent=2))
