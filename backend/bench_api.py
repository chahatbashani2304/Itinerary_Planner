import time

import httpx

URL = "http://127.0.0.1:8000/recommend"
BODY = {
    "query": "romantic evening walk with a quiet atmosphere",
    "lat": 28.75, "lon": 77.1175, "hour": 21,
}


def pct(xs, q):
    xs = sorted(xs)
    return xs[int(q * (len(xs) - 1))]


with httpx.Client(timeout=10) as client:
    for _ in range(3):  # warm-up: model, weather cache
        client.post(URL, json=BODY)
    server, total = [], []
    for _ in range(100):
        t0 = time.perf_counter()
        r = client.post(URL, json=BODY)
        r.raise_for_status()
        total.append((time.perf_counter() - t0) * 1000)
        server.append(r.json()["latency_ms"])

for name, xs in (("rank only (server)", server), ("end-to-end", total)):
    print(f"{name:<20} p50 {pct(xs, .5):6.1f} ms   p95 {pct(xs, .95):6.1f} ms   max {max(xs):6.1f} ms")