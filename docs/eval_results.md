# Evaluation results

Generated 2026-12-17 with K=5. nDCG@5 per persona.

## dev (8 personas)

| persona | A v0 TF-IDF | B FAISS only | C re-ranked (lam=0.2) |
|---|---|---|---|
| romantic night out from DTU | 0.636 | 0.936 | 0.922 |
| family day with kids | 0.000 | 0.807 | 0.807 |
| spiritual morning | 0.809 | 0.429 | 0.527 |
| history buff | 0.840 | 0.803 | 0.803 |
| bargain shopping | 0.625 | 0.700 | 0.709 |
| rainy day indoors | 0.741 | 0.251 | 0.888 |
| street food evening | 0.477 | 0.569 | 0.569 |
| early morning green walk | 0.821 | 0.793 | 0.793 |
| **mean nDCG** | **0.619** | **0.661** | **0.752** |
| **mean P@5** | **0.500** | **0.550** | **0.650** |
| **mean nDCG, dry only** | **0.601** | **0.720** | **0.733** |

## holdout (4 personas)

| persona | A v0 TF-IDF | B FAISS only | C re-ranked (lam=0.2) |
|---|---|---|---|
| gentle elderly parents visit | 0.821 | 0.906 | 0.793 |
| budget lunchtime date | 0.712 | 0.494 | 0.494 |
| sunrise photography | 0.445 | 0.248 | 0.248 |
| late night food after ten | 0.555 | 0.380 | 0.380 |
| **mean nDCG** | **0.634** | **0.507** | **0.479** |
| **mean P@5** | **0.550** | **0.450** | **0.400** |
