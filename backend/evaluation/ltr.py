import json
import sys
from statistics import mean

import lightgbm as lgb
import numpy as np

from app.engine.features import FEATURE_NAMES, build_rows, category_vectors
from app.engine.index import PlaceIndex
from app.engine.ranker import INDOOR, RAIN_PENALTY, UserRequest
from evaluation.run_eval import PERSONAS, faiss_only, ndcg_at_k, reranked

# Fixed in advance. Do not tune these against the LOPO scores.
PARAMS = dict(
    objective="lambdarank", n_estimators=60, learning_rate=0.05,
    num_leaves=4, min_child_samples=5, subsample=0.8, subsample_freq=1,
    colsample_bytree=0.8, reg_lambda=1.0, random_state=0,
    deterministic=True, force_row_wise=True, n_jobs=1, verbose=-1,
)


def load_personas(split: str) -> list[dict]:
    return [p for p in json.loads(PERSONAS.read_text())
            if p.get("split", "dev") == split]


def to_request(p: dict) -> UserRequest:
    return UserRequest(query=p["query"], lat=p["lat"], lon=p["lon"],
                       hour=p["hour"], budget=p.get("budget"), lam=0.2)


def matrix(idx, cat_vecs, p):
    rows = build_rows(idx, to_request(p), cat_vecs)
    X = np.array([v for _, v in rows], dtype=float)
    y = np.array([p["relevance"].get(pl["id"], 0) for pl, _ in rows], dtype=int)
    return X, y, [pl["id"] for pl, _ in rows]


def gated_ranking(scores, ids, rain: bool) -> list[str]:
    """Min-max the model scores, then apply the rain gate as a rule."""
    s = np.asarray(scores, dtype=float)
    span = s.max() - s.min()
    s = (s - s.min()) / span if span > 1e-12 else np.ones_like(s)
    if rain:
        s = np.where([i in INDOOR for i in ids], s, s * RAIN_PENALTY)
    return [ids[i] for i in np.argsort(-s, kind="stable")]


def fit(Xs, ys, shuffle_seed=None):
    y = np.concatenate(ys)
    if shuffle_seed is not None:  # sanity check: labels shuffled within each persona
        rng = np.random.default_rng(shuffle_seed)
        y = np.concatenate([rng.permutation(v) for v in ys])
    model = lgb.LGBMRanker(**PARAMS)
    model.fit(np.vstack(Xs), y, group=[len(v) for v in ys])
    return model


def lopo(idx, cat_vecs, personas, shuffle_seed=None, cols=None):
    data = [matrix(idx, cat_vecs, p) for p in personas]
    sel = (
        [FEATURE_NAMES.index(c) for c in cols]
        if cols else list(range(len(FEATURE_NAMES)))
    )
    scores, importances = [], []
    for i, p in enumerate(personas):
        train = [d for j, d in enumerate(data) if j != i]
        model = fit([d[0][:, sel] for d in train], [d[1] for d in train], shuffle_seed)
        X, _, ids = data[i]
        ranked = gated_ranking(model.predict(X[:, sel]), ids, p.get("rain", False))
        scores.append(ndcg_at_k(ranked, p["relevance"]))
        importances.append(model.booster_.feature_importance(importance_type="gain"))
    return scores, np.mean(importances, axis=0)

def main():
    idx = PlaceIndex.from_file()
    cat_vecs = category_vectors(idx.places)
    dev = load_personas("dev")
    for p in dev:
        assert p["relevance"], f"{p['name']}: no labels"

    lgbm, imp = lopo(idx, cat_vecs, dev)
    shuffled = np.mean(
        [lopo(idx, cat_vecs, dev, shuffle_seed=s)[0] for s in range(5)], axis=0
    )
    cols = {
        "B faiss": [ndcg_at_k(faiss_only(idx, p), p["relevance"]) for p in dev],
        "B+gate": [ndcg_at_k(reranked(idx, p, 0.0), p["relevance"]) for p in dev],
        "C lam.2": [ndcg_at_k(reranked(idx, p, 0.2), p["relevance"]) for p in dev],
        "LGBM": lgbm,
        "LGBM shuf": list(shuffled),
    }

    print(f"{'persona':<30}" + "".join(f"{c:>11}" for c in cols))
    for i, p in enumerate(dev):
        print(f"{p['name'][:28]:<30}" + "".join(f"{v[i]:>11.3f}" for v in cols.values()))
    dry = [i for i, p in enumerate(dev) if not p.get("rain")]
    print("-" * (30 + 11 * len(cols)))
    print(f"{'mean (all)':<30}" + "".join(f"{mean(v):>11.3f}" for v in cols.values()))
    print(f"{'mean (dry only)':<30}"
          + "".join(f"{mean(v[i] for i in dry):>11.3f}" for v in cols.values()))

    print("\nFeature importance (mean gain across folds):")
    for name, g in sorted(zip(FEATURE_NAMES, imp), key=lambda t: -t[1]):
        print(f"  {name:<12} {g:8.2f}")
GROUPS = {
    "semantic only": ["sem_raw", "sem_norm", "sem_rank"],
    "+ cat_match": ["sem_raw", "sem_norm", "sem_rank", "cat_match"],
    "+ proximity": ["sem_raw", "sem_norm", "sem_rank", "cat_match",
                    "proximity", "distance_km"],
}


def ablate():
    idx = PlaceIndex.from_file()
    cat_vecs = category_vectors(idx.places)
    dev = load_personas("dev")
    dry = [i for i, p in enumerate(dev) if not p.get("rain")]
    print(f"{'feature group':<18}{'all':>8}{'dry only':>10}")
    for name, cols in GROUPS.items():
        s, _ = lopo(idx, cat_vecs, dev, cols=cols)
        print(f"{name:<18}{mean(s):>8.3f}{mean(s[i] for i in dry):>10.3f}")



if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "ablate":
        ablate()
    else:
        main()