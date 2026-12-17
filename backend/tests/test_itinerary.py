import math
import random

from app.engine.itinerary import (
    build_itinerary, nearest_neighbor, route_length, two_opt,
)

START = (28.75, 77.1175)


def make_places(n, seed=0):
    rng = random.Random(seed)
    return [dict(id=f"p{i}", name=f"p{i}",
                 lat=rng.uniform(28.5, 28.7), lon=rng.uniform(77.1, 77.3))
            for i in range(n)]


def test_every_place_used_once_and_days_are_balanced():
    places = make_places(10)
    plan = build_itinerary(places, days=2, start=START)
    stops = [s["id"] for d in plan for s in d["stops"]]
    assert sorted(stops) == sorted(p["id"] for p in places)
    assert all(len(d["stops"]) <= math.ceil(10 / 2) for d in plan)


def test_two_opt_never_lengthens_the_route():
    pts = [(p["lat"], p["lon"]) for p in make_places(8, seed=3)]
    nn = nearest_neighbor(pts, START)
    assert route_length(two_opt(nn, pts, START), pts, START) <= \
        route_length(nn, pts, START) + 1e-9


def test_more_days_than_places_does_not_crash():
    plan = build_itinerary(make_places(2), days=5, start=START)
    assert sum(len(d["stops"]) for d in plan) == 2