# Evaluation

## Setup
- 12 hand-labelled personas (8 dev, 4 holdout). Relevance: 2 = ideal, 1 = acceptable. Labels were written before looking at model output.
- Metrics: nDCG@5 and precision@5. Weather is fixed per persona so runs are repeatable.
- Systems: A, the original v0 TF-IDF recommender; B, FAISS semantic search only; C, FAISS plus the re-ranker at λ = 0.2 with the rain gate.
- Dev personas were used to choose λ and to find data problems. The holdout set was run once, at the end.

## Findings
1. **The rain gate is the clear win.** The rainy-day persona went from 0.25 (B) to <<value>> (C).
2. **Soft context features add little.** On dry personas the best λ sweep value gave about +0.01 over λ = 0, which is within noise on this sample. Above λ = 0.4, results fall, and λ = 1.0 collapses (0.17), because static priors cannot rank for a query.
3. **A data bug, not a model bug.** A feature ablation showed that removing budget helped. The cause was wrong budget tags (free temples tagged medium), traced with `budget_check.py` and corrected from verified entry prices.
4. **v0 wins on explicit category queries** because its input names the category. This suggests a category-match feature.

## Results
See `docs/eval_results.md` (regenerate with `python -m evaluation.report`).

- Dev: <<mean nDCG for A, B, C>>
- Holdout: <<mean nDCG for A, B, C>>

## Caveats
- Data was edited after seeing dev results (budget tags), so dev numbers are slightly optimistic. Only the holdout figure is unbiased.
- 12 personas show a trend, not statistical significance.
- Labels come from one person and encode a judgement of situational fit.
- The ablation changes one feature at a time on a small sample.