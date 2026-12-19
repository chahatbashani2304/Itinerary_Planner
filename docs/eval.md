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

## Learned ranker (LightGBM LambdaRank)
- Setup: leave-one-persona-out over 8 dev personas, 12 features (semantic score and rank, category match, proximity, distance, rating, safety, time, crowd, budget, outdoor). The rain gate stays a rule. Hyperparameters fixed in advance (4 leaves, 60 trees) and not tuned.
- Result: mean nDCG@5 0.569 (dry-only 0.559) against 0.752 (0.733) for the hand-weighted ranker and 0.720 for semantic search alone on dry personas.
- Negative control: the same pipeline trained on shuffled labels scored 0.229, so the model learns real signal, but not enough.
- Feature-group ablation (leave-one-persona-out, nDCG@5, all / dry only):
  semantic only 0.714 / 0.690; + category match 0.670 / 0.673; + proximity and distance 0.661 / 0.692; all 12 features 0.569 / 0.559.
  Reference: plain semantic search 0.720 dry-only, hand-weighted ranker 0.733 dry-only.
- Reading: with semantic features alone the learned model lands near plain semantic search. The first three rows differ by less than the noise level on 7-8 personas. The only large drop comes when the remaining context features (rating, safety, time, crowd, budget, outdoor) are added, which fits the finding that these are query-independent priors that a small training set fits but does not generalise.
- Not isolated: I did not test which of those six features causes the drop. The conclusion rests on a single grouped comparison.
- Decision: the learned ranker is not used. 7 training queries per fold are too few. More labelled queries (about 20-30) are the next step, not more modelling.