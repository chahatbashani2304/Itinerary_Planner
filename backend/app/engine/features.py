from .context import Weather
from .embedding import embed
from .index import PlaceIndex
from .ranker import INDOOR, UserRequest, _minmax, context_features

FEATURE_NAMES = [
    "sem_raw", "sem_norm", "sem_rank", "cat_match",
    "proximity", "distance_km", "rating", "safety",
    "time", "crowd", "budget", "outdoor",
]


def category_vectors(places: list[dict]) -> dict:
    cats = sorted({p["category"] for p in places})
    vecs = embed([f"a {c} place" for c in cats])
    return dict(zip(cats, vecs))


def build_rows(idx: PlaceIndex, req: UserRequest, cat_vecs: dict | None = None):
    """One (place, feature vector) pair per place, for one request.
    The rain gate is deliberately not a feature: it is applied as a rule."""
    cat_vecs = cat_vecs or category_vectors(idx.places)
    cands = idx.search(req.query, len(idx.places))
    norm = _minmax([s for _, s in cands])
    qvec = embed([req.query])[0]
    n = len(cands)

    rows = []
    for rank, ((place, raw), sn) in enumerate(zip(cands, norm)):
        f, dist = context_features(place, req, Weather())
        rows.append((place, [
            raw,
            sn,
            rank / max(n - 1, 1),
            float(qvec @ cat_vecs[place["category"]]),
            f["proximity"],
            dist,
            f["rating"],
            f["safety"],
            f["time"],
            f["crowd"],
            f["budget"],
            float(place["id"] not in INDOOR),
        ]))
    return rows