import pytest

from app.engine.context import Weather
from app.engine.ranker import (
    RAIN_PENALTY, UserRequest, context_features, hour_to_bucket, rerank, time_fit,
)


def place(pid, **kw):
    base = dict(id=pid, name=pid, category="x", best_time="day", rating=4.5,
                budget="low", lat=28.61, lon=77.21, crowd_prior="low",
                safety_prior=0.8, description="")
    base.update(kw)
    return base


REQ = UserRequest(query="q", lat=28.61, lon=77.21, hour=12, lam=0.2)


def test_hour_buckets():
    assert [hour_to_bucket(h) for h in (3, 5, 11, 17, 23)] == [
        "night", "morning", "day", "evening", "night"]


def test_time_fit_wraps_around_the_clock():
    assert time_fit("day", "day") == 1.0
    assert time_fit("night", "morning") == pytest.approx(0.6)


def test_rain_penalises_outdoor_places_only():
    outdoor, indoor = place("lodhi-garden"), place("national-museum")
    cands = [(outdoor, 1.0), (indoor, 1.0)]
    dry = {r["place"]["id"]: r["score"] for r in rerank(cands, REQ, Weather(False), 2)}
    wet = {r["place"]["id"]: r["score"] for r in rerank(cands, REQ, Weather(True), 2)}
    assert dry["lodhi-garden"] == pytest.approx(dry["national-museum"])
    assert wet["national-museum"] == pytest.approx(dry["national-museum"])
    assert wet["lodhi-garden"] == pytest.approx(dry["lodhi-garden"] * RAIN_PENALTY)


def test_no_budget_means_no_budget_penalty():
    expensive = place("p", budget="high")
    no_budget, _ = context_features(expensive, REQ, Weather())
    low_budget, _ = context_features(
        expensive, UserRequest(query="q", lat=28.61, lon=77.21, hour=12, budget="low"),
        Weather())
    assert no_budget["budget"] == 1.0
    assert low_budget["budget"] == pytest.approx(0.3)


def test_nearer_place_has_higher_proximity():
    near, far = place("n"), place("f", lat=28.80, lon=77.30)
    f_near, _ = context_features(near, REQ, Weather())
    f_far, _ = context_features(far, REQ, Weather())
    assert f_near["proximity"] > f_far["proximity"]