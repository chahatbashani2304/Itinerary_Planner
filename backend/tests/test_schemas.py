import pytest
from pydantic import ValidationError

from app.schemas import PoolRequestIn, RecommendRequest

OK = dict(query="heritage", lat=28.7, lon=77.1, hour=10)


def test_valid_request_gets_defaults():
    r = RecommendRequest(**OK)
    assert r.lam == 0.2 and r.budget is None


@pytest.mark.parametrize("bad", [
    {"lat": 19.0}, {"lon": 90.0}, {"hour": 24}, {"lam": 1.5},
    {"budget": "cheap"}, {"query": "a"},
])
def test_invalid_recommend_requests_are_rejected(bad):
    with pytest.raises(ValidationError):
        RecommendRequest(**{**OK, **bad})


def test_pool_request_rejects_unknown_traveller_type():
    with pytest.raises(ValidationError):
        PoolRequestIn(user_type="group", budget="low", smoker=False,
                      lat=28.6, lon=77.2, destination="red-fort", depart_hour=10)