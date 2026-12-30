from datetime import datetime
from typing import Optional
from sqlmodel import SQLModel, Field


class Reading(SQLModel, table=True):
    __tablename__ = "readings"
    reading_id: Optional[int] = Field(default=None, primary_key=True)
    device_id: str
    metric: str
    value: float
    unit: Optional[str] = None
    recorded_at: datetime