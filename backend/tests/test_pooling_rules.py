import pytest

from app.engine.pooling import Rider, compat_weight


def rider(**kw):
    base = dict(id="a", user_type="single", budget="medium", smoker=False,
                lat=28.63, lon=77.22, destination="red-fort", depart_hour=14.0)
    base.update(kw)
    return Rider(**base)


def test_identical_riders_score_one():
    assert compat_weight(rider(), rider(id="b")) == pytest.approx(1.0)


@pytest.mark.parametrize("change", [
    {"destination": "qutub-minar"},
    {"depart_hour": 16.0},
    {"smoker": True},
    {"lat": 28.0, "lon": 77.9},
])
def test_hard_constraints_block_pairing(change):
    assert compat_weight(rider(), rider(id="b", **change)) is None