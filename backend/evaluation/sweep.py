import json
from statistics import mean

from app.engine import ranker
from app.engine.index import PlaceIndex
from evaluation.run_eval import PERSONAS, ndcg_at_k, reranked

idx = PlaceIndex.from_file()
personas = [
    p for p in json.loads(PERSONAS.read_text()) if p.get("split", "dev") == "dev"
]


def evaluate(lam):
    return [ndcg_at_k(reranked(idx, p, lam), p["relevance"]) for p in personas]


def summarise(scores):
    dry = [s for s, p in zip(scores, personas) if not p.get("rain")]
    return mean(scores), mean(dry)


print("lambda sweep (nDCG@5): all personas | excluding rainy")
for lam in (0.0, 0.1, 0.2, 0.3, 0.4, 0.5, 0.7, 1.0):
    a, d = summarise(evaluate(lam))
    print(f"  lam={lam:<4} {a:.3f} | {d:.3f}")

print("\nablation at lam=0.3: drop one context feature, renormalise the rest")
base = dict(ranker.CONTEXT_WEIGHTS)
a, d = summarise(evaluate(0.3))
print(f"  {'(none)':<10} {a:.3f} | {d:.3f}")
for drop in base:
    rest = {k: v for k, v in base.items() if k != drop}
    total = sum(rest.values())
    ranker.CONTEXT_WEIGHTS.clear()
    ranker.CONTEXT_WEIGHTS.update({k: v / total for k, v in rest.items()})
    ranker.CONTEXT_WEIGHTS[drop] = 0.0
    a, d = summarise(evaluate(0.3))
    print(f"  -{drop:<9} {a:.3f} | {d:.3f}")
ranker.CONTEXT_WEIGHTS.clear()
ranker.CONTEXT_WEIGHTS.update(base)