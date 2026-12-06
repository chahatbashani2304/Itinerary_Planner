import math
from collections import defaultdict
from dataclasses import dataclass
from itertools import combinations

import networkx as nx
from geopy.distance import geodesic

LEVEL = {"low": 0, "medium": 1, "high": 2}
MAX_TIME_GAP_H = 1.0
MAX_PICKUP_KM = 15.0


@dataclass(frozen=True)
class Rider:
    id: str
    user_type: str  # single | couple | family
    budget: str
    smoker: bool
    lat: float
    lon: float
    destination: str  # place id
    depart_hour: float


def compat_weight(a: Rider, b: Rider) -> float | None:
    """None if the pair may not share a cab, else a weight in (0, 1]."""
    if a.destination != b.destination:
        return None
    gap = abs(a.depart_hour - b.depart_hour)
    if gap > MAX_TIME_GAP_H:
        return None
    if a.smoker != b.smoker:  # hard constraint for a shared cab
        return None
    km = geodesic((a.lat, a.lon), (b.lat, b.lon)).km
    if km > MAX_PICKUP_KM:
        return None

    proximity = math.exp(-km / 5)
    time_fit = 1 - gap / MAX_TIME_GAP_H
    budget_fit = 1 - abs(LEVEL[a.budget] - LEVEL[b.budget]) / 2
    type_fit = 1.0 if a.user_type == b.user_type else 0.5
    return 0.4 * proximity + 0.3 * time_fit + 0.2 * budget_fit + 0.1 * type_fit


def build_graph(riders: list[Rider]) -> nx.Graph:
    g = nx.Graph()
    g.add_nodes_from(r.id for r in riders)
    by_dest = defaultdict(list)
    for r in riders:
        by_dest[r.destination].append(r)
    # Only riders heading to the same place can be pooled, so build edges
    # per destination instead of over all n^2 pairs.
    for group in by_dest.values():
        for a, b in combinations(group, 2):
            w = compat_weight(a, b)
            if w is not None:
                g.add_edge(a.id, b.id, weight=w)
    return g


def blossom_match(g: nx.Graph, maxcardinality: bool = False) -> set[tuple]:
    """Exact maximum-weight matching (Edmonds' Blossom algorithm)."""
    return nx.max_weight_matching(g, maxcardinality=maxcardinality)


def greedy_match(g: nx.Graph) -> set[tuple]:
    """Baseline: take the heaviest remaining edge whose riders are both free."""
    used, pairs = set(), set()
    for u, v, w in sorted(g.edges(data="weight"), key=lambda e: -e[2]):
        if u not in used and v not in used:
            pairs.add((u, v))
            used.update((u, v))
    return pairs


def total_weight(g: nx.Graph, pairs) -> float:
    return sum(g[u][v]["weight"] for u, v in pairs)