from datetime import datetime, timezone
import jwt
from fastapi import Depends, FastAPI, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel
from sqlalchemy.exc import OperationalError
from sqlmodel import Session, select

from .db import get_session
from .models import User
from .security import check_password, create_token, decode_token, hash_password

app = FastAPI(title="Auth service")
bearer = HTTPBearer(auto_error=False)


class LoginRequest(BaseModel):
    username: str
    password: str


class PasswordChange(BaseModel):
    current_password: str
    new_password: str


def current_username(creds: HTTPAuthorizationCredentials = Depends(bearer)) -> str:
    if creds is None:
        raise HTTPException(401, "Missing token")
    try:
        return decode_token(creds.credentials)["sub"]
    except jwt.PyJWTError:
        raise HTTPException(401, "Invalid or expired token")


def find_user(session: Session, username: str):
    try:
        return session.exec(select(User).where(User.username == username)).first()
    except OperationalError:
        raise HTTPException(503, "Service unavailable, please try again later")


@app.get("/auth/health")
def health():
    return {"status": "ok"}


@app.post("/auth/login")
def login(body: LoginRequest, session: Session = Depends(get_session)):
    user = find_user(session, body.username)                               # READ
    if user is None or not check_password(body.password, user.password_hash):
        raise HTTPException(401, "Invalid username or password")
    user.last_login_at = datetime.now(timezone.utc)                         # UPDATE
    session.add(user)
    session.commit()
    return {"access_token": create_token(user.username), "token_type": "bearer"}


@app.get("/auth/me")
def me(username: str = Depends(current_username), session: Session = Depends(get_session)):
    user = find_user(session, username)
    if user is None:
        raise HTTPException(404, "User not found")
    return {"user_id": user.user_id, "username": user.username,
            "created_at": user.created_at, "last_login_at": user.last_login_at}


@app.get("/auth/verify")
def verify(username: str = Depends(current_username)):
    return {"username": username}


@app.put("/auth/password")
def change_password(body: PasswordChange, username: str = Depends(current_username),
                    session: Session = Depends(get_session)):
    user = find_user(session, username)
    if user is None or not check_password(body.current_password, user.password_hash):
        raise HTTPException(401, "Current password is incorrect")
    user.password_hash = hash_password(body.new_password)                   # UPDATE
    session.add(user)
    session.commit()
    return {"message": "Password changed"}