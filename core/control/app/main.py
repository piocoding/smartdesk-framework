from contextlib import asynccontextmanager
from datetime import datetime, timezone
from typing import Literal, Optional
from fastapi import Depends, FastAPI, HTTPException, Query, Response
from fastapi.responses import JSONResponse
from pydantic import BaseModel, model_validator
from sqlalchemy.exc import OperationalError
from sqlmodel import Session, select

from . import registry_client
from .controller import Controller
from .db import get_session
from .models import ActuatorAction, Threshold

controller = Controller()


@asynccontextmanager
async def lifespan(app):
    controller.start()
    yield
    controller.stop()


app = FastAPI(title="Control service", lifespan=lifespan)


@app.exception_handler(OperationalError)
def database_down(request, exc):
    return JSONResponse(status_code=503, content={"detail": "Service unavailable, please try again later"})


@app.exception_handler(registry_client.RegistryUnavailable)
def registry_down(request, exc):
    return JSONResponse(status_code=503, content={"detail": "Registry service unavailable"})


class ThresholdIn(BaseModel):
    device_id: str
    metric: str
    on_value: float
    off_value: float

    @model_validator(mode="after")
    def check_gap(self):
        if self.off_value >= self.on_value:
            raise ValueError("off_value must be lower than on_value")
        return self


class Command(BaseModel):
    action: Literal["on", "off"]


def get_actuator_or_error(device_id):
    device = registry_client.get_device(device_id)
    if device is None:
        raise HTTPException(404, "Device not found in registry")
    if device["type"] != "actuator":
        raise HTTPException(400, "Device is not an actuator")
    return device


@app.get("/control/health")
def health():
    return {"status": "ok"}


# ---------- thresholds ----------
@app.get("/control/thresholds")
def list_thresholds(device_id: Optional[str] = None, session: Session = Depends(get_session)):
    query = select(Threshold)
    if device_id:
        query = query.where(Threshold.device_id == device_id)
    return session.exec(query.order_by(Threshold.device_id, Threshold.metric)).all()      # READ


@app.put("/control/thresholds")
def set_threshold(body: ThresholdIn, session: Session = Depends(get_session)):
    get_actuator_or_error(body.device_id)
    rule = session.exec(select(Threshold).where(Threshold.device_id == body.device_id,
                                                Threshold.metric == body.metric)).first()
    if rule is None:
        rule = Threshold(**body.model_dump())                                              # CREATE
    else:
        rule.on_value, rule.off_value = body.on_value, body.off_value                     # UPDATE
    rule.updated_at = datetime.now(timezone.utc)
    session.add(rule)
    session.commit()
    session.refresh(rule)
    return rule


@app.delete("/control/thresholds/{threshold_id}", status_code=204)
def delete_threshold(threshold_id: int, session: Session = Depends(get_session)):
    rule = session.get(Threshold, threshold_id)
    if rule is None:
        raise HTTPException(404, "Threshold not found")
    session.delete(rule)                                                                   # DELETE
    session.commit()
    controller.forget(rule.device_id, rule.metric)
    return Response(status_code=204)


# ---------- manual control ----------
@app.post("/control/devices/{device_id}/command")
def manual_command(device_id: str, body: Command):
    device = get_actuator_or_error(device_id)
    if device["status"] != "online":
        raise HTTPException(409, "Device is offline")
    if controller.is_pending(device_id):
        raise HTTPException(409, "Still waiting for the previous command")
    registry_client.set_mode(device_id, "manual")          # a manual command overrides auto mode
    action_id = controller.send(device_id, body.action, "manual")
    return {"action_id": action_id, "mode": "manual"}


@app.post("/control/devices/{device_id}/auto")
def return_to_auto(device_id: str):
    get_actuator_or_error(device_id)
    registry_client.set_mode(device_id, "auto")
    controller.apply_auto(device_id, controller.wanted(device_id))
    return {"mode": "auto"}


@app.get("/control/devices/{device_id}/state")
def actuator_state(device_id: str):
    return controller.snapshot(device_id)


# ---------- action log ----------
@app.get("/control/actions")
def list_actions(device_id: Optional[str] = None, limit: int = Query(50, ge=1, le=500),
                 session: Session = Depends(get_session)):
    query = select(ActuatorAction)
    if device_id:
        query = query.where(ActuatorAction.device_id == device_id)
    return session.exec(query.order_by(ActuatorAction.created_at.desc()).limit(limit)).all()   # READ