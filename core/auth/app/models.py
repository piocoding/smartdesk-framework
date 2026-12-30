from datetime import datetime
from typing import Optional
from sqlmodel import SQLModel, Field


class User(SQLModel, table=True):
    __tablename__ = "users"
    user_id: Optional[int] = Field(default=None, primary_key=True)
    username: str
    password_hash: str
    created_at: Optional[datetime] = None
    last_login_at: Optional[datetime] = None