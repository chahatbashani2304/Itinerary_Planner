import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "backend" / "legacy_flask"))

from app import places_data  # the old DataFrame


def slugify(name: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")


records = []
for _, row in places_data.iterrows():
    lat, lon = row["location"]
    records.append({
        "id": slugify(row["place"]),
        "name": row["place"],
        "category": row["type"],
        "best_time": row["best_time"],
        "rating": float(row["rating"]),
        "budget": row["budget"],
        "lat": lat,
        "lon": lon,
        "crowd_prior": row["crowded"],                       # synthetic prior
        "safety_prior": round((10 - int(row["crime_rate"])) / 10, 2),  # synthetic prior
        "description": "",                                   # filled in next step
    })

out = ROOT / "data" / "places.json"
out.write_text(json.dumps(records, indent=2, ensure_ascii=False))
print(f"Wrote {len(records)} places to {out}")