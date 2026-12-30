from contextlib import asynccontextmanager
from datetime import datetime, timezone
from typing import Literal, Optional
from fastapi import Depends, FastAPI, HTTPException, Response
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from sqlalchemy.exc import OperationalError
from sqlmodel import Session, select

from . import mqtt_listener
from .db import get_session
from .models import Alert, Device


@asynccontextmanager
async def lifespan(app):
    client = mqtt_listener.start()
    yield
    client.loop_stop()
    client.disconnect()


app = FastAPI(title="Registry service", lifespan=lifespan)


@app.exception_handler(OperationalError)
def database_down(request, exc):
    return JSONResponse(status_code=503, content={"detail": "Service unavailable, please try again later"})


class DeviceCreate(BaseModel):
    device_id: str
    name: str
    type: Literal["sensor", "actuator"]
    model: Optional[str] = None
    bus: Literal["gpio"]
    address_or_pin: str


class DeviceUpdate(BaseModel):
    name: Optional[str] = None
    mode: Optional[Literal["auto", "manual"]] = None


def get_device_or_404(session, device_id):
    device = session.get(Device, device_id)
    if device is None:
        raise HTTPException(404, "Device not found")
    return device


@app.get("/registry/health")
def health():
    return {"status": "ok"}


@app.get("/registry/devices")
def list_devices(status: Optional[str] = None, session: Session = Depends(get_session)):
    query = select(Device)
    if status:
        query = query.where(Device.status == status)
    return session.exec(query.order_by(Device.registered_at)).all()                # READ


@app.get("/registry/devices/{device_id}")
def get_device(device_id: str, session: Session = Depends(get_session)):
    return get_device_or_404(session, device_id)


@app.post("/registry/devices", status_code=201)
def register_device(body: DeviceCreate, session: Session = Depends(get_session)):
    if session.get(Device, body.device_id):
        raise HTTPException(409, "A device with this ID already exists")
    pin_taken = session.exec(select(Device).where(Device.bus == "gpio",
                                                  Device.address_or_pin == body.address_or_pin)).first()
    if pin_taken:
        raise HTTPException(409, f"{body.address_or_pin} is already used by {pin_taken.device_id}")
    device = Device(**body.model_dump(), registered_at=datetime.now(timezone.utc))
    session.add(device)                                                             # CREATE
    session.commit()
    session.refresh(device)
    return device


@app.patch("/registry/devices/{device_id}")
def update_device(device_id: str, body: DeviceUpdate, session: Session = Depends(get_session)):
    device = get_device_or_404(session, device_id)
    for field, value in body.model_dump(exclude_none=True).items():
        setattr(device, field, value)                                               # UPDATE
    session.add(device)
    session.commit()
    session.refresh(device)
    return device


@app.delete("/registry/devices/{device_id}", status_code=204)
def delete_device(device_id: str, session: Session = Depends(get_session)):
    device = get_device_or_404(session, device_id)
    session.delete(device)                                                          # DELETE
    session.commit()
    return Response(status_code=204)


@app.get("/registry/alerts")
def list_alerts(status: Optional[str] = None, session: Session = Depends(get_session)):
    query = select(Alert)
    if status:
        query = query.where(Alert.status == status)
    return session.exec(query.order_by(Alert.created_at.desc())).all()


@app.patch("/registry/alerts/{alert_id}/read")
def mark_alert_read(alert_id: int, session: Session = Depends(get_session)):
    alert = session.get(Alert, alert_id)
    if alert is None:
        raise HTTPException(404, "Alert not found")
    alert.status = "read"
    alert.updated_at = datetime.now(timezone.utc)
    session.add(alert)
    session.commit()
    return alert