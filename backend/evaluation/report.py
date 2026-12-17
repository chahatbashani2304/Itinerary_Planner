import json
from datetime import date
from pathlib import Path
from statistics import mean

from app.engine.index import PlaceIndex
from evaluation.run_eval import (
    K, PERSONAS, faiss_only, ndcg_at_k, precision_at_k, reranked, v0_baseline,
)

LAM = 0.2
OUT = Path(__file__).resolve().parents[2] / "docs" / "eval_results.md"


def main():
    idx = PlaceIndex.from_file()
    all_personas = json.loads(PERSONAS.read_text())
    systems = {
        "A v0 TF-IDF": lambda p: v0_baseline(idx.places, p["prefs"]),
        "B FAISS only": lambda p: faiss_only(idx, p),
        f"C re-ranked (lam={LAM})": lambda p: reranked(idx, p, LAM),
    }
    names = list(systems)

    lines = ["# Evaluation results", "",
             f"Generated {date.today()} with K={K}. nDCG@{K} per persona.", ""]
    for split in ("dev", "holdout"):
        ps = [p for p in all_personas if p.get("split", "dev") == split]
        if not ps:
            continue
        for p in ps:
            assert p["relevance"], f"{p['name']}: no labels"
        lines += [f"## {split} ({len(ps)} personas)", "",
                  "| persona | " + " | ".join(names) + " |",
                  "|---|" + "---|" * len(names)]
        nd = {n: [] for n in names}
        pr = {n: [] for n in names}
        for p in ps:
            cells = []
            for n in names:
                ids = systems[n](p)
                nd[n].append(ndcg_at_k(ids, p["relevance"]))
                pr[n].append(precision_at_k(ids, p["relevance"]))
                cells.append(f"{nd[n][-1]:.3f}")
            lines.append(f"| {p['name']} | " + " | ".join(cells) + " |")
        lines.append("| **mean nDCG** | " + " | ".join(f"**{mean(nd[n]):.3f}**" for n in names) + " |")
        lines.append("| **mean P@5** | " + " | ".join(f"**{mean(pr[n]):.3f}**" for n in names) + " |")
        dry = [i for i, p in enumerate(ps) if not p.get("rain")]
        if len(dry) < len(ps):
            lines.append("| **mean nDCG, dry only** | "
                         + " | ".join(f"**{mean(nd[n][i] for i in dry):.3f}**" for n in names) + " |")
        lines.append("")

    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text("\n".join(lines))
    print("\n".join(lines))
    print(f"\nWritten to {OUT}")


if __name__ == "__main__":
    main()