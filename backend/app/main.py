import time
import uuid
import os
import logging

import redis

from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException

from .db import Base, SessionLocal, engine
from .models import Itinerary, PoolRequest
from .schemas import (
    ItineraryRequest, ItineraryResponse, PlaceResult,
    PoolRequestIn, PoolRequestOut, RecommendRequest, RecommendResponse,
)

from .engine.context import fetch_weather
from .engine.index import PlaceIndex
from .engine.itinerary import build_itinerary
from .engine.ranker import UserRequest, rerank

state: dict = {}
WEATHER_TTL_S = 600
POOL_STREAM = "pool:requests"
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Load the model and build the index once at startup, not per request
    Base.metadata.create_all(engine)
    state["index"] = PlaceIndex.from_file()
    state["weather_cache"] = {}
    state["place_ids"] = {p["id"] for p in state["index"].places}
    state["redis"] = redis.Redis.from_url(
        os.environ.get("REDIS_URL", "redis://localhost:6379/0"),
        decode_responses=True,
    )
    yield
    state.clear()


app = FastAPI(title="Bharat Bhraman", lifespan=lifespan)


def cached_weather(lat: float, lon: float):
    key = (round(lat, 1), round(lon, 1))
    hit = state["weather_cache"].get(key)
    now = time.time()
    if hit and now - hit[0] < WEATHER_TTL_S:
        return hit[1]
    weather = fetch_weather(lat, lon)
    state["weather_cache"][key] = (now, weather)
    return weather


def run_ranking(body: RecommendRequest, top_k: int):
    idx = state["index"]
    weather = cached_weather(body.lat, body.lon)
    req = UserRequest(
        query=body.query, lat=body.lat, lon=body.lon, hour=body.hour,
        budget=body.budget, crowd_tolerance=body.crowd_tolerance, lam=body.lam,
    )
    t0 = time.perf_counter()
    candidates = idx.search(body.query, len(idx.places))
    rows = rerank(candidates, req, weather, top_k=top_k)
    return rows, weather, (time.perf_counter() - t0) * 1000


@app.get("/health")
def health():
    return {"status": "ok", "places": len(state["index"].places)}


@app.post("/recommend", response_model=RecommendResponse)
def recommend(body: RecommendRequest):
    rows, weather, ms = run_ranking(body, body.top_k)
    return RecommendResponse(
        is_raining=weather.is_raining,
        latency_ms=round(ms, 1),
        results=[
            PlaceResult(
                id=r["place"]["id"], name=r["place"]["name"],
                category=r["place"]["category"],
                score=round(r["score"], 4), semantic=round(r["semantic"], 4),
                context=round(r["context"], 4),
                distance_km=round(r["distance_km"], 1),
                features={k: round(v, 3) for k, v in r["features"].items()},
            )
            for r in rows
        ],
    )


@app.post("/itinerary", response_model=ItineraryResponse)
def itinerary(body: ItineraryRequest):
    n = min(body.days * 5, len(state["index"].places))
    rows, weather, _ = run_ranking(body, n)
    plan = build_itinerary(
        [r["place"] for r in rows], days=body.days, start=(body.lat, body.lon)
    )
    days_out = [
        {
            "day": d["day"],
            "km": round(d["km"], 1),
            "naive_km": round(d["naive_km"], 1),
            "stops": [{"id": s["id"], "name": s["name"]} for s in d["stops"]],
        }
        for d in plan
    ]
    row = Itinerary(
        request=body.model_dump(),
        plan={"is_raining": weather.is_raining, "days": days_out},
    )
    with SessionLocal() as db:
        db.add(row)
        db.commit()
    return ItineraryResponse(
        id=str(row.id), is_raining=weather.is_raining, days=days_out
    )


@app.get("/itinerary/{itinerary_id}", response_model=ItineraryResponse)
def get_itinerary(itinerary_id: uuid.UUID):
    with SessionLocal() as db:
        row = db.get(Itinerary, itinerary_id)
    if row is None:
        raise HTTPException(status_code=404, detail="Itinerary not found")
    return ItineraryResponse(id=str(row.id), **row.plan)


@app.post("/pool/requests", response_model=PoolRequestOut, status_code=202)
def create_pool_request(body: PoolRequestIn):
    if body.destination not in state["place_ids"]:
        raise HTTPException(status_code=422, detail="Unknown destination id")
    row = PoolRequest(rider=body.model_dump())
    with SessionLocal() as db:
        db.add(row)
        db.commit()
    try:
        state["redis"].xadd(POOL_STREAM, {"id": str(row.id)})
    except redis.RedisError:
        logger.warning("Could not enqueue pool request %s; it remains pending", row.id)
    return PoolRequestOut(id=str(row.id), status="pending")


@app.get("/pool/requests/{request_id}", response_model=PoolRequestOut)
def get_pool_request(request_id: uuid.UUID):
    with SessionLocal() as db:
        row = db.get(PoolRequest, request_id)
    if row is None:
        raise HTTPException(status_code=404, detail="Pool request not found")
    return PoolRequestOut(
        id=str(row.id),
        status=row.status,
        partner_id=str(row.partner_id) if row.partner_id else None,
    )