from itertools import permutations

from app.engine.index import PlaceIndex
from app.engine.itinerary import build_itinerary, route_length
from app.engine.ranker import UserRequest, rerank
from app.engine.context import Weather

DTU = (28.7500, 77.1175)

idx = PlaceIndex.from_file()
query = "heritage monuments and good food"
req = UserRequest(query=query, lat=DTU[0], lon=DTU[1], hour=10, lam=0.5)
places = [r["place"] for r in rerank(idx.search(query, k=25), req, Weather(), top_k=10)]

for day in build_itinerary(places, days=2, start=DTU):
    pts = [(s["lat"], s["lon"]) for s in day["stops"]]
    best = min(route_length(list(o), pts, DTU) for o in permutations(range(len(pts))))
    gap = (day["km"] / best - 1) * 100
    print(f"Day {day['day']}: 2-opt {day['km']:.2f} km, optimal {best:.2f} km, gap {gap:.1f}%")