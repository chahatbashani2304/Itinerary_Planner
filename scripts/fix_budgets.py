import json
from pathlib import Path

PATH = Path(__file__).resolve().parent.parent / "data" / "places.json"

# Convention: budget = typical cost per person for a visit (entry + usual spend).
# Only change a tag after verifying the price yourself.
FIXES = {
    "bangla-sahib-gurudwara": "low",
    "lotus-temple": "low",
    "iskcon-temple": "low",
    "humayun-tomb": "low",
    "safdarjung-tomb": "low",
    "delhi-ridge": "low",
    "garden-of-five-senses": "low",
    "majnu-ka-tila": "low",
}

places = json.loads(PATH.read_text())
known = {p["id"] for p in places}
assert set(FIXES) <= known, f"Unknown ids: {set(FIXES) - known}"
for p in places:
    if p["id"] in FIXES:
        p["budget"] = FIXES[p["id"]]
PATH.write_text(json.dumps(places, indent=2, ensure_ascii=False))
print("Updated", len(FIXES), "budget tags")