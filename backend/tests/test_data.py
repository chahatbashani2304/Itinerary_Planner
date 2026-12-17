import json
from pathlib import Path

PLACES = json.loads(
    (Path(__file__).resolve().parents[2] / "data" / "places.json").read_text()
)
LEVELS = {"low", "medium", "high"}


def test_ids_are_unique():
    ids = [p["id"] for p in PLACES]
    assert len(ids) == len(set(ids))


def test_coordinates_inside_delhi_ncr():
    for p in PLACES:
        assert 28.3 <= p["lat"] <= 28.8, p["id"]
        assert 76.9 <= p["lon"] <= 77.4, p["id"]


def test_fields_are_valid():
    for p in PLACES:
        assert p["description"].strip(), p["id"]
        assert p["budget"] in LEVELS, p["id"]
        assert p["crowd_prior"] in LEVELS, p["id"]
        assert 0.0 <= p["safety_prior"] <= 1.0, p["id"]
        assert 1.0 <= p["rating"] <= 5.0, p["id"]