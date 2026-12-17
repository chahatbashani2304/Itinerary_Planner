import random
import sys
import time

import httpx

BASE = "http://127.0.0.1:8000"


def check(cond: bool, msg: str):
    print(("PASS  " if cond else "FAIL  ") + msg)
    if not cond:
        sys.exit(1)


def main():
    c = httpx.Client(base_url=BASE, timeout=15)

    h = c.get("/health").json()
    check(h["status"] == "ok" and h["places"] == 35, "health reports 35 places")

    body = {"query": "heritage monuments and good food",
            "lat": 28.75, "lon": 77.1175, "hour": 10}
    r = c.post("/recommend", json=body).json()
    scores = [x["score"] for x in r["results"]]
    check(len(scores) == 5 and scores == sorted(scores, reverse=True),
          "recommend returns 5 results in score order")

    check(c.post("/recommend", json={**body, "lat": 10.0}).status_code == 422,
          "out-of-range latitude is rejected with 422")

    created = c.post("/itinerary", json={**body, "days": 2}).json()
    fetched = c.get(f"/itinerary/{created['id']}").json()
    check(created == fetched, "itinerary survives a round trip through Postgres")
    stops = [s["id"] for d in created["days"] for s in d["stops"]]
    check(len(stops) == len(set(stops)), "no place appears on two days")

    # Pooling: two compatible riders and one that cannot match.
    # Run against a fresh database, or leftover pending riders can interfere.
    hour = round(random.uniform(1, 23), 2)
    rider = {"user_type": "single", "budget": "medium", "smoker": False,
             "lat": 28.63, "lon": 77.22, "destination": "jantar-mantar",
             "depart_hour": hour}
    a = c.post("/pool/requests", json=rider).json()["id"]
    b = c.post("/pool/requests", json={**rider, "lat": 28.64, "lon": 77.23,
                                       "depart_hour": hour + 0.25}).json()["id"]
    lone = c.post("/pool/requests", json={**rider, "destination": "qutub-minar",
                                          "depart_hour": hour}).json()["id"]

    deadline = time.time() + 30
    while time.time() < deadline:
        ra = c.get(f"/pool/requests/{a}").json()
        if ra["status"] == "matched":
            break
        time.sleep(1)
    rb = c.get(f"/pool/requests/{b}").json()
    rl = c.get(f"/pool/requests/{lone}").json()
    check(ra["status"] == "matched" and rb["status"] == "matched",
          "worker matched the two compatible riders")
    check(ra["partner_id"] == b and rb["partner_id"] == a, "partners are reciprocal")
    check(rl["status"] == "pending", "rider with no compatible partner stays pending")
    print("\nAll smoke checks passed.")


if __name__ == "__main__":
    main()