import numpy as np
import math
from geopy.distance import geodesic
from sklearn.cluster import KMeans

def balanced_assign(pts, centers, cap):
    """Greedy capacity-constrained assignment: closest (point, centre) pairs first."""
    pairs = sorted(
        (dist_km(pts[i], tuple(c)), i, k)
        for i in range(len(pts))
        for k, c in enumerate(centers)
    )
    labels = [-1] * len(pts)
    counts = [0] * len(centers)
    for _, i, k in pairs:
        if labels[i] == -1 and counts[k] < cap:
            labels[i] = k
            counts[k] += 1
    return labels

def dist_km(a, b) -> float:
    return geodesic(a, b).km


def route_length(order, pts, start) -> float:
    """Length of an open path: start -> pts[order[0]] -> ... -> pts[order[-1]]."""
    total = dist_km(start, pts[order[0]])
    for i in range(len(order) - 1):
        total += dist_km(pts[order[i]], pts[order[i + 1]])
    return total


def nearest_neighbor(pts, start) -> list[int]:
    remaining = set(range(len(pts)))
    cur, order = start, []
    while remaining:
        nxt = min(remaining, key=lambda i: dist_km(cur, pts[i]))
        order.append(nxt)
        remaining.remove(nxt)
        cur = pts[nxt]
    return order


def two_opt(order, pts, start) -> list[int]:
    best = order[:]
    best_len = route_length(best, pts, start)
    improved = True
    while improved:
        improved = False
        for i in range(len(best) - 1):
            for j in range(i + 1, len(best)):
                cand = best[:i] + best[i : j + 1][::-1] + best[j + 1 :]
                cand_len = route_length(cand, pts, start)
                if cand_len < best_len - 1e-9:
                    best, best_len, improved = cand, cand_len, True
    return best


def build_itinerary(places: list[dict], days: int, start: tuple, seed: int = 0):
    pts = [(p["lat"], p["lon"]) for p in places]
    k = min(days, len(places))
    km = KMeans(n_clusters=k, n_init=10, random_state=seed).fit(np.array(pts))
    cap = math.ceil(len(places) / k)
    labels = balanced_assign(pts, km.cluster_centers_, cap)

    plan = []
    for cluster in range(k):
        idxs = [i for i, lab in enumerate(labels) if lab == cluster]
        day_pts = [pts[i] for i in idxs]
        order = two_opt(nearest_neighbor(day_pts, start), day_pts, start)
        plan.append({
            "stops": [places[idxs[o]] for o in order],
            "km": route_length(order, day_pts, start),
            "naive_km": route_length(list(range(len(idxs))), day_pts, start),
        })

    plan.sort(key=lambda d: d["km"])
    for n, day in enumerate(plan, start=1):
        day["day"] = n
    return plan