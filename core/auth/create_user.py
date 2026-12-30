import getpass
import sys
from datetime import datetime, timezone
from sqlmodel import Session, select
from app.db import engine
from app.models import User
from app.security import hash_password

username = sys.argv[1] if len(sys.argv) > 1 else input("Username: ")
password = getpass.getpass("Password: ")
if password != getpass.getpass("Repeat password: "):
    sys.exit("Passwords do not match")

with Session(engine) as session:
    if session.exec(select(User).where(User.username == username)).first():
        sys.exit("User already exists")
    session.add(User(username=username, password_hash=hash_password(password),
                     created_at=datetime.now(timezone.utc)))                # CREATE
    session.commit()
print(f"Created user {username}")