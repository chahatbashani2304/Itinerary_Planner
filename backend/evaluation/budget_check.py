import json

from evaluation.run_eval import PERSONAS
from app.engine.index import PlaceIndex
from app.engine.ranker import LEVEL

places = {p["id"]: p for p in PlaceIndex.from_file().places}
for persona in json.loads(PERSONAS.read_text()):
    if persona.get("split", "dev") != "dev" or not persona.get("budget"):
        continue
    limit = LEVEL[persona["budget"]]
    clash = [
        f"{pid} ({places[pid]['budget']}, label {g})"
        for pid, g in persona["relevance"].items()
        if LEVEL[places[pid]["budget"]] > limit
    ]
    print(f"{persona['name']} [budget={persona['budget']}]: {clash or 'no clashes'}")