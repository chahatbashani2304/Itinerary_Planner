import json
from pathlib import Path

PATH = Path(__file__).resolve().parent.parent / "data" / "places.json"

FIXES = {
    "iskcon-temple": (28.5576, 77.2587),  # replace with the value you copied from Google Maps
}

places = json.loads(PATH.read_text())
for p in places:
    if p["id"] in FIXES:
        p["lat"], p["lon"] = FIXES[p["id"]]
PATH.write_text(json.dumps(places, indent=2, ensure_ascii=False))
print("Fixed", list(FIXES))