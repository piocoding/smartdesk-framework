from datetime import datetime
from typing import Optional
from sqlalchemy import Column
from sqlalchemy.dialects.postgresql import JSONB
from sqlmodel import SQLModel, Field


class Device(SQLModel, table=True):
    __tablename__ = "devices"
    device_id: str = Field(primary_key=True)
    name: str
    type: str
    model: Optional[str] = None
    bus: str
    address_or_pin: str
    capabilities: Optional[dict] = Field(default=None, sa_column=Column(JSONB))
    mode: str = "auto"
    status: str = "offline"
    registered_at: Optional[datetime] = None
    last_seen: Optional[datetime] = None


class Alert(SQLModel, table=True):
    __tablename__ = "alerts"
    alert_id: Optional[int] = Field(default=None, primary_key=True)
    device_id: Optional[str] = Field(default=None, foreign_key="devices.device_id")
    type: Optional[str] = None
    priority: Optional[str] = None
    message: Optional[str] = None
    status: str = "unread"
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None