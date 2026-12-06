import json
import math
import sys
from pathlib import Path
from statistics import mean

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from app.engine.context import Weather
from app.engine.index import PlaceIndex
from app.engine.ranker import UserRequest, rerank

K = 5
PERSONAS = Path(__file__).parent / "personas.json"


def dcg(gains):
    return sum(g / math.log2(i + 2) for i, g in enumerate(gains))


def ndcg_at_k(ranked_ids, rel, k=K):
    ideal = dcg(sorted(rel.values(), reverse=True)[:k])
    if ideal == 0:
        return 0.0
    return dcg([rel.get(i, 0) for i in ranked_ids[:k]]) / ideal


def precision_at_k(ranked_ids, rel, k=K):
    return sum(1 for i in ranked_ids[:k] if rel.get(i, 0) > 0) / k


def v0_baseline(places, prefs, k=K):
    """The original v0 recommender: TF-IDF over categorical tags only."""
    docs = [
        (p["category"] + " ") * 3 + f"{p['best_time']} {p['budget']} {p['crowd_prior']}"
        for p in places
    ]
    tf = TfidfVectorizer(stop_words="english")
    matrix = tf.fit_transform(docs)
    scores = cosine_similarity(tf.transform([prefs]), matrix).flatten()
    return [places[i]["id"] for i in scores.argsort()[::-1][:k]]


def faiss_only(idx, p, k=K):
    return [pl["id"] for pl, _ in idx.search(p["query"], k)]


def reranked(idx, p, lam, k=K):
    req = UserRequest(
        query=p["query"], lat=p["lat"], lon=p["lon"], hour=p["hour"],
        budget=p.get("budget"), lam=lam,
    )
    rows = rerank(
        idx.search(p["query"], len(idx.places)),
        req, Weather(is_raining=p.get("rain", False)), top_k=k,
    )
    return [r["place"]["id"] for r in rows]


def main():
    idx = PlaceIndex.from_file()
    places = idx.places
    known = {p["id"] for p in places}
    split = sys.argv[1] if len(sys.argv) > 1 else "dev"
    personas = [
        p for p in json.loads(PERSONAS.read_text()) if p.get("split", "dev") == split
    ]
    print(f"Split: {split} ({len(personas)} personas)")
    for p in personas:
        assert p["relevance"], f"{p['name']}: fill in relevance labels first"

    for p in personas:
        bad = set(p["relevance"]) - known
        assert not bad, f"{p['name']}: unknown place ids {bad}"

    systems = {
        "A: v0 TF-IDF": lambda p: v0_baseline(places, p["prefs"]),
        "B: FAISS only (lam=0)": lambda p: faiss_only(idx, p),
        "C: re-ranked (lam=0.5)": lambda p: reranked(idx, p, 0.5),
    }

    results = {name: {"ndcg": [], "prec": []} for name in systems}
    print(f"{'persona':<34}" + "".join(f"{n[:2]:>14}" for n in systems))
    for p in personas:
        row = f"{p['name'][:32]:<34}"
        for name, fn in systems.items():
            ids = fn(p)
            n = ndcg_at_k(ids, p["relevance"])
            results[name]["ndcg"].append(n)
            results[name]["prec"].append(precision_at_k(ids, p["relevance"]))
            row += f"{n:>14.3f}"
        print(row)

    print(f"\nMean over {len(personas)} personas (k={K})")
    for name, r in results.items():
        print(f"  {name:<26} nDCG@{K} {mean(r['ndcg']):.3f}   P@{K} {mean(r['prec']):.3f}")


if __name__ == "__main__":
    main()