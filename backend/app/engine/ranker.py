import math
from dataclasses import dataclass

from geopy.distance import geodesic

from .context import Weather

TIME_BUCKETS = ["morning", "day", "evening", "night"]
LEVEL = {"low": 0, "medium": 1, "high": 2}

# Heuristic: places that stay usable in the rain. Move this into places.json later.
INDOOR = {
    "national-museum", "nehru-planetarium", "select-citywalk-mall",
    "kingdom-of-dreams", "ski-india", "national-rail-museum",
}

CONTEXT_WEIGHTS = {
    "proximity": 0.30,
    "time": 0.20,
    "rating": 0.15,
    "safety": 0.15,
    "crowd": 0.10,
    "budget": 0.10,
}
assert abs(sum(CONTEXT_WEIGHTS.values()) - 1.0) < 1e-9

RAIN_PENALTY = 0.4  # outdoor places keep only 40% of their score in rain

@dataclass
class UserRequest:
    query: str
    lat: float
    lon: float
    hour: int
    budget: str | None = None
    crowd_tolerance: str = "medium"
    lam: float = 0.2


def hour_to_bucket(h: int) -> str:
    if 5 <= h < 11:
        return "morning"
    if 11 <= h < 17:
        return "day"
    if 17 <= h < 20:
        return "evening"
    return "night"


def time_fit(place_time: str, bucket: str) -> float:
    d = abs(TIME_BUCKETS.index(place_time) - TIME_BUCKETS.index(bucket))
    d = min(d, len(TIME_BUCKETS) - d)  # buckets wrap around the clock
    return {0: 1.0, 1: 0.6, 2: 0.2}[d]


def _minmax(xs: list[float]) -> list[float]:
    lo, hi = min(xs), max(xs)
    if hi - lo < 1e-9:
        return [1.0] * len(xs)
    return [(x - lo) / (hi - lo) for x in xs]


def context_features(place: dict, req: UserRequest, weather: Weather):
    dist = geodesic((req.lat, req.lon), (place["lat"], place["lon"])).km
    too_crowded = max(0, LEVEL[place["crowd_prior"]] - LEVEL[req.crowd_tolerance])
    feats = {
        "proximity": math.exp(-dist / 10),
        "rating": min(max(place["rating"] - 4.0, 0.0), 1.0),
        "safety": place["safety_prior"],
        "time": time_fit(place["best_time"], hour_to_bucket(req.hour)),
        "crowd": 1 - too_crowded / 2,
        "budget": 1.0 if req.budget is None or LEVEL[place["budget"]] <= LEVEL[req.budget] else 0.3,
    }
    return feats, dist


def rerank(candidates, req: UserRequest, weather: Weather, top_k: int = 5):
    sems = _minmax([score for _, score in candidates])
    rows = []
    for (place, _), sem in zip(candidates, sems):
        feats, dist = context_features(place, req, weather)
        ctx = sum(CONTEXT_WEIGHTS[k] * v for k, v in feats.items())
        
        score = (1 - req.lam) * sem + req.lam * ctx
        if weather.is_raining and place["id"] not in INDOOR:
            score *= RAIN_PENALTY
        rows.append({
            "place": place,
            "score": score,
            "semantic": sem,
            "context": ctx,
            "distance_km": dist,
            "features": feats,
        })
    rows.sort(key=lambda r: r["score"], reverse=True)
    return rows[:top_k]