import json
import sys
from pathlib import Path

from app.engine.context import Weather
from app.engine.index import PlaceIndex
from app.engine.ranker import UserRequest, rerank

name = sys.argv[1]
personas = json.loads((Path(__file__).parent / "personas.json").read_text())
p = next(x for x in personas if x["name"] == name)
rel = p["relevance"]

idx = PlaceIndex.from_file()
cands = idx.search(p["query"], len(idx.places))
weather = Weather(is_raining=p.get("rain", False))
print(f"{name} | rain={weather.is_raining} | hour={p['hour']}")

faiss_rank = {pl["id"]: i + 1 for i, (pl, _) in enumerate(cands)}
print("\nRelevant places and their FAISS rank:")
for pid, g in sorted(rel.items(), key=lambda kv: -kv[1]):
    print(f"  label {g}  rank {faiss_rank.get(pid)}  {pid}")

req = UserRequest(
    query=p["query"], lat=p["lat"], lon=p["lon"], hour=p["hour"],
    budget=p.get("budget", "medium"), lam=0.5,
)
print("\nRe-ranked top 8 (label | score | semantic | context | km):")
for r in rerank(cands, req, weather, top_k=8):
    pl = r["place"]
    print(
        f"  {rel.get(pl['id'], 0)} | {r['score']:.3f} | {r['semantic']:.2f} | "
        f"{r['context']:.2f} | {r['distance_km']:5.1f}  {pl['name']}"
    )