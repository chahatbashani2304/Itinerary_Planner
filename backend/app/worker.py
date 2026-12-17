import logging
import os
import time
import uuid
from datetime import datetime, timedelta, timezone

import redis
from sqlalchemy import select

from .db import Base, SessionLocal, engine
from .engine.pooling import Rider, blossom_match, build_graph
from .models import PoolRequest

STREAM = "pool:requests"
GROUP = "pool-workers"
CONSUMER = os.environ.get("WORKER_NAME", "worker-1")
WINDOW_S = float(os.environ.get("POOL_WINDOW_S", "5"))
EXPIRE_AFTER = timedelta(minutes=30)

log = logging.getLogger("worker")


def to_rider(row: PoolRequest) -> Rider:
    r = row.rider
    return Rider(
        id=str(row.id), user_type=r["user_type"], budget=r["budget"],
        smoker=r["smoker"], lat=r["lat"], lon=r["lon"],
        destination=r["destination"], depart_hour=r["depart_hour"],
    )


def match_pending() -> tuple[int, int]:
    """Match all pending requests in one transaction. Returns (pairs, expired)."""
    with SessionLocal() as db:
        rows = db.scalars(
            select(PoolRequest)
            .where(PoolRequest.status == "pending")
            .with_for_update(skip_locked=True)  # safe if a second worker ever runs
        ).all()
        if not rows:
            return 0, 0

        by_id = {str(r.id): r for r in rows}
        pairs = blossom_match(build_graph([to_rider(r) for r in rows]))
        for a, b in pairs:
            by_id[a].status = by_id[b].status = "matched"
            by_id[a].partner_id = uuid.UUID(b)
            by_id[b].partner_id = uuid.UUID(a)

        cutoff = datetime.now(timezone.utc) - EXPIRE_AFTER
        expired = 0
        for r in rows:
            if r.status == "pending" and r.created_at < cutoff:
                r.status = "expired"
                expired += 1

        db.commit()
        return len(pairs), expired


def main():
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s")
    Base.metadata.create_all(engine)
    rds = redis.Redis.from_url(
        os.environ.get("REDIS_URL", "redis://localhost:6379/0"),
        decode_responses=True,
    )
    try:
        rds.xgroup_create(STREAM, GROUP, id="0", mkstream=True)
    except redis.ResponseError as e:
        if "BUSYGROUP" not in str(e):  # group already exists
            raise

    acc: list[str] = []
    last_run = 0.0
    cursor = "0"  # first drain this consumer's unacknowledged backlog, then ">"
    log.info("worker %s started, window %.1fs", CONSUMER, WINDOW_S)

    while True:
        resp = rds.xreadgroup(GROUP, CONSUMER, {STREAM: cursor}, count=500, block=1000)
        entries = resp[0][1] if resp else []
        if cursor != ">":
            cursor = entries[-1][0] if entries else ">"
        acc.extend(eid for eid, _ in entries)

        if time.monotonic() - last_run >= WINDOW_S:
            try:
                pairs, expired = match_pending()
            except Exception:
                log.exception("matching failed; leaving stream entries unacked")
            else:
                if pairs or expired:
                    log.info("matched %d pairs, expired %d", pairs, expired)
                if acc:
                    rds.xack(STREAM, GROUP, *acc)  # ack only after the commit
                    acc.clear()
            last_run = time.monotonic()


if __name__ == "__main__":
    main()