from datetime import datetime
from typing import Optional
from sqlmodel import SQLModel, Field


class Threshold(SQLModel, table=True):
    __tablename__ = "thresholds"
    threshold_id: Optional[int] = Field(default=None, primary_key=True)
    device_id: str                      # the actuator this rule controls, e.g. fan-1
    metric: str                         # the reading it reacts to, e.g. temperature
    on_value: float
    off_value: float
    updated_at: Optional[datetime] = None


class ActuatorAction(SQLModel, table=True):
    __tablename__ = "actuator_actions"
    action_id: Optional[int] = Field(default=None, primary_key=True)
    device_id: str
    preset_id: Optional[int] = None
    action: str
    value: Optional[float] = None       # the reading that caused an auto action
    trigger: str                        # auto / manual
    result: Optional[str] = None        # ok / failed / timeout (filled in by the ack)
    created_at: Optional[datetime] = None