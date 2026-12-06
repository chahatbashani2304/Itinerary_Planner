from app.engine.context import fetch_weather
from app.engine.index import PlaceIndex
from app.engine.itinerary import build_itinerary
from app.engine.ranker import UserRequest, rerank

DTU = (28.7500, 77.1175)

idx = PlaceIndex.from_file()
weather = fetch_weather(*DTU)

query = "heritage monuments and good food"
req = UserRequest(query=query, lat=DTU[0], lon=DTU[1], hour=10, lam=0.5)
ranked = rerank(idx.search(query, k=25), req, weather, top_k=10)
places = [r["place"] for r in ranked]

plan = build_itinerary(places, days=2, start=DTU)
for day in plan:
    print(f"\nDay {day['day']}: {day['km']:.1f} km (naive order: {day['naive_km']:.1f} km)")
    for s in day["stops"]:
        print(f"   - {s['name']}")