import random
import time
from statistics import mean

from app.engine.pooling import (
    Rider, blossom_match, build_graph, greedy_match, total_weight,
)

DESTINATIONS = ["india-gate", "red-fort", "qutub-minar", "lotus-temple", "akshardham-temple"]


def make_riders(n: int, seed: int) -> list[Rider]:
    rng = random.Random(seed)
    return [
        Rider(
            id=f"r{i}",
            user_type=rng.choice(["single", "couple", "family"]),
            budget=rng.choice(["low", "medium", "high"]),
            smoker=rng.random() < 0.25,
            lat=rng.uniform(28.45, 28.75),
            lon=rng.uniform(77.05, 77.35),
            destination=rng.choice(DESTINATIONS),
            depart_hour=rng.uniform(9, 18),
        )
        for i in range(n)
    ]


def run(n: int, seeds: int):
    gains, blossom_wins = [], 0
    pairs_g, pairs_b = [], []
    for seed in range(seeds):
        g = build_graph(make_riders(n, seed))
        mg, mb = greedy_match(g), blossom_match(g)
        wg, wb = total_weight(g, mg), total_weight(g, mb)
        assert wb >= wg - 1e-9, "Blossom must never lose to greedy"
        gains.append((wb / wg - 1) * 100 if wg else 0.0)
        blossom_wins += wb > wg + 1e-9
        pairs_g.append(len(mg))
        pairs_b.append(len(mb))
    print(f"n={n:<4} greedy pairs {mean(pairs_g):5.1f} | blossom pairs {mean(pairs_b):5.1f} | "
          f"blossom better on {blossom_wins}/{seeds} seeds | "
          f"mean weight gain {mean(gains):.2f}% | max gain {max(gains):.2f}%")


for n in (40, 100, 200):
    run(n, seeds=50)

g = build_graph(make_riders(300, 0))
t0 = time.perf_counter()
blossom_match(g)
print(f"\nBlossom on 300 riders: {(time.perf_counter() - t0) * 1000:.0f} ms, "
      f"{g.number_of_edges()} edges")