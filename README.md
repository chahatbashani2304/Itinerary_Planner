# Bharat Bhraman

A Delhi trip-planning backend. It retrieves places with semantic search, re-ranks them with live context (weather, time of day, distance), builds multi-day routes, and pairs riders for shared cabs. It evolved from a hackathon prototype (kept in `backend/legacy_flask/`).

## Architecture

```mermaid
flowchart LR
  Client -->|POST /recommend, /itinerary| API
  Client -->|POST /pool/requests| API
  API --> IDX[(FAISS HNSW index, in memory)]
  API --> PG[(PostgreSQL, JSONB)]
  API -->|XADD| RS[(Redis Streams)]
  RS -->|XREADGROUP| W[Worker]
  W -->|Blossom matching, one transaction| PG
  W -->|XACK after commit| RS
  API -.->|live weather, cached 10 min| OM[Open-Meteo]
```

Two deployables share one codebase: the **API** (`app.main`) and the **pooling worker** (`app.worker`).

## What is built

| Component | Implementation |
|---|---|
| Retrieval | MiniLM sentence embeddings (all-MiniLM-L6-v2), FAISS HNSW index over place descriptions |
| Re-ranking | `(1 - λ) · semantic + λ · context`, λ = 0.2. Context = proximity, time-of-day fit, rating, safety prior, crowd, budget. Rain is a hard gate: outdoor places keep 40% of their score |
| Evaluation | nDCG@5 and P@5 over hand-labelled personas, dev/holdout split, λ sweep, feature ablation |
| Itineraries | Capacity-constrained k-means for days, nearest neighbour plus 2-opt for order. Stored as JSONB |
| Ride pooling | Compatibility graph plus exact maximum-weight matching (Edmonds' Blossom, via NetworkX) |
| Queue | Redis Streams consumer group. Postgres is the source of truth, the stream is the wake-up signal. Ack after commit (at-least-once, idempotent) |
| Serving | FastAPI, Pydantic validation (including a Delhi-NCR bounding box), Docker Compose |

## Run it

```bash
docker compose up --build        # API on :8000, Swagger at /docs
python scripts/smoke_test.py     # end-to-end checks (use a fresh DB: docker compose down -v)
cd backend && python -m pytest -q
```

Local development without containers: start `docker compose up -d db redis`, then `python -m uvicorn app.main:app --reload` and `python -m app.worker` from `backend/`.

## Results

Full tables and method: [`docs/eval.md`](docs/eval.md) and [`docs/pooling.md`](docs/pooling.md).

- **Ranking:** <<one sentence from docs/eval.md: the rain gate result plus the holdout mean>>.
- **Latency:** `/recommend` p50 9.0 ms, p95 11.5 ms (100 sequential requests, one CPU process, 35 places, warm weather cache).
- **Pooling:** on synthetic riders, Blossom matched 6% more riders than greedy at n=100 and 9% more at n=200, and was never worse. At n=40 the difference was negligible.

## Limitations

- **Small, partly synthetic data.** 35 places. Crowd and safety values are synthetic priors, not measurements.
- **Evaluation is small.** 8 dev and 4 holdout personas, labelled by one person. Treat differences below about 0.05 nDCG as noise.
- **Soft context features add little.** The measured gain comes from the hard rain gate. Static priors are query-independent popularity signals.
- **Routing uses straight-line distance**, not road travel time. Selection and routing are decoupled, so a spread-out shortlist gives long days.
- **Opening hours are not modelled.** Time is a soft preference, not a hard constraint.
- **Worker:** at-least-once delivery, a single consumer, no retry limit or dead-letter queue. It re-matches all pending requests every window.
- **Pooling benchmark uses generated riders**, so absolute numbers depend on the generator.
- **No authentication.** Ids are unguessable but not access-controlled.
- **The React app in `frontend/` is the original prototype UI** and is not connected to this API.

## Planned (not built)

- LightGBM learning-to-rank with leave-one-persona-out evaluation
- Tool-calling LLM agent over the engine
- OAuth 2.0
- Cloud Run deployment of a small slice

## Repository layout

```
backend/app/engine/    retrieval, ranking, itinerary, pooling
backend/app/           API, schemas, models, worker
backend/evaluation/    personas, evaluation, sweep, report
backend/tests/         pytest suite
backend/legacy_flask/  original prototype and notebooks (kept for comparison)
data/places.json       place data
docs/                  evaluation and pooling notes
scripts/               data build and smoke test
```