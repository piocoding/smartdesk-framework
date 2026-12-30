from contextlib import asynccontextmanager
from datetime import datetime, timedelta, timezone
from typing import Literal, Optional
from fastapi import Depends, FastAPI, Query
from fastapi.responses import JSONResponse
from sqlalchemy import text
from sqlalchemy.exc import OperationalError
from sqlmodel import Session

from . import mqtt_listener
from .db import get_session


@asynccontextmanager
async def lifespan(app):
    client = mqtt_listener.start()
    yield
    client.loop_stop()
    client.disconnect()


app = FastAPI(title="Telemetry service", lifespan=lifespan)


@app.exception_handler(OperationalError)
def database_down(request, exc):
    return JSONResponse(status_code=503, content={"detail": "Service unavailable, please try again later"})


def now():
    return datetime.now(timezone.utc)


@app.get("/telemetry/health")
def health():
    return {"status": "ok"}


@app.get("/telemetry/latest")
def latest(device_id: Optional[str] = None, session: Session = Depends(get_session)):
    """The newest value of every metric, for every device (or one device)."""
    where = "WHERE device_id = :device_id" if device_id else ""
    params = {"device_id": device_id} if device_id else {}
    rows = session.execute(text(f"""
        SELECT DISTINCT ON (device_id, metric)
               device_id, metric, value, unit, recorded_at AT TIME ZONE 'UTC' AS recorded_at
        FROM readings {where}
        ORDER BY device_id, metric, recorded_at DESC"""), params)                    # READ
    return rows.mappings().all()


@app.get("/telemetry/history")
def history(device_id: str, metric: str,
            hours: float = Query(1, gt=0, le=168),
            bucket: Literal["raw", "minute", "hour"] = "raw",
            limit: int = Query(1000, ge=1, le=10000),
            session: Session = Depends(get_session)):
    """Readings for one metric over the last N hours, raw or averaged per minute/hour."""
    params = {"device_id": device_id, "metric": metric,
              "since": now() - timedelta(hours=hours), "limit": limit}
    match = "device_id = :device_id AND metric = :metric AND recorded_at >= :since"
    if bucket == "raw":
        sql = f"""
            SELECT * FROM (
                SELECT recorded_at AT TIME ZONE 'UTC' AS time, value
                FROM readings WHERE {match}
                ORDER BY recorded_at DESC LIMIT :limit) newest
            ORDER BY time"""
    else:   # bucket can only be "minute" or "hour" here, so it is safe inside the SQL
        sql = f"""
            SELECT date_trunc('{bucket}', recorded_at) AT TIME ZONE 'UTC' AS time,
                   round(avg(value)::numeric, 2) AS value, min(value) AS min, max(value) AS max,
                   count(*) AS samples
            FROM readings WHERE {match}
            GROUP BY 1 ORDER BY 1 LIMIT :limit"""
    return session.execute(text(sql), params).mappings().all()                        # READ


@app.delete("/telemetry/readings")
def delete_old_readings(older_than_days: int = Query(..., ge=1), session: Session = Depends(get_session)):
    """Data retention: remove readings older than N days."""
    result = session.execute(text("DELETE FROM readings WHERE recorded_at < :cutoff"),
                             {"cutoff": now() - timedelta(days=older_than_days)})     # DELETE
    session.commit()
    return {"deleted": result.rowcount}


@app.delete("/telemetry/devices/{device_id}/readings")
def delete_device_readings(device_id: str, session: Session = Depends(get_session)):
    """Remove all readings of one device, e.g. after it is deleted from the registry."""
    result = session.execute(text("DELETE FROM readings WHERE device_id = :device_id"),
                             {"device_id": device_id})                                 # DELETE
    session.commit()
    return {"deleted": result.rowcount}