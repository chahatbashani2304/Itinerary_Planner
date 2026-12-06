from app.engine.context import fetch_weather
from app.engine.index import PlaceIndex
from app.engine.ranker import UserRequest, rerank

DTU = (28.7500, 77.1175)

idx = PlaceIndex.from_file()
weather = fetch_weather(*DTU)
print("Weather:", weather)

query = "romantic evening walk with a quiet atmosphere"
candidates = idx.search(query, k=20)

for lam in (0.0, 0.5, 1.0):
    req = UserRequest(query=query, lat=DTU[0], lon=DTU[1], hour=21, lam=lam)
    print(f"\nlambda = {lam}")
    for r in rerank(candidates, req, weather, top_k=5):
        print(f"  {r['score']:.3f}  {r['place']['name']:<28} {r['distance_km']:5.1f} km")