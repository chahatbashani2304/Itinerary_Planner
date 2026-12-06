import json
from pathlib import Path

import faiss

from .embedding import embed

DATA_PATH = Path(__file__).resolve().parents[3] / "data" / "places.json"


def place_document(p: dict) -> str:
    return (
        f"{p['name']}. A {p['category']} place, best visited at "
        f"{p['best_time']}. {p['description']}"
    )


class PlaceIndex:
    def __init__(self, places: list[dict], m: int = 32):
        self.places = places
        vecs = embed([place_document(p) for p in places])
        dim = vecs.shape[1]
        self.index = faiss.IndexHNSWFlat(dim, m, faiss.METRIC_INNER_PRODUCT)
        self.index.hnsw.efConstruction = 200
        self.index.add(vecs)
        self.index.hnsw.efSearch = 64

    @classmethod
    def from_file(cls, path: Path = DATA_PATH) -> "PlaceIndex":
        return cls(json.loads(path.read_text()))

    def search(self, query: str, k: int = 20) -> list[tuple[dict, float]]:
        k = min(k, len(self.places))
        scores, idxs = self.index.search(embed([query]), k)
        return [
            (self.places[i], float(s))
            for i, s in zip(idxs[0], scores[0])
            if i != -1
        ]