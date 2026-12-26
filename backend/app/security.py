"""Passwords, login tokens and role checks."""

from datetime import datetime, timedelta, timezone

import jwt
from fastapi import Depends, HTTPException
from fastapi.security import OAuth2PasswordBearer
from pwdlib import PasswordHash
from sqlalchemy.orm import Session

from app.config import settings
from app.database import get_db
from app.models.user import User

password_hasher = PasswordHash.recommended()
read_token = OAuth2PasswordBearer(tokenUrl="auth/login")


def hash_password(password: str) -> str:
    """Turn a password into a hash. The hash cannot be turned back."""
    return password_hasher.hash(password)


def check_password(password: str, password_hash: str) -> bool:
    return password_hasher.verify(password, password_hash)


def create_token(user: User) -> str:
    """A signed pass that says who the user is, for a limited time."""
    expires = datetime.now(timezone.utc) + timedelta(minutes=settings.token_minutes)
    return jwt.encode({"sub": str(user.id), "exp": expires}, settings.secret_key, algorithm="HS256")


def get_current_user(token: str = Depends(read_token), db: Session = Depends(get_db)) -> User:
    """Find the user behind the token. Runs on every protected request."""
    refused = HTTPException(401, "Please log in again", headers={"WWW-Authenticate": "Bearer"})
    try:
        data = jwt.decode(token, settings.secret_key, algorithms=["HS256"])
        user = db.get(User, int(data["sub"]))
    except (jwt.InvalidTokenError, KeyError, ValueError):
        raise refused
    if user is None or not user.is_active:
        raise refused
    return user


def allow(*roles: str):
    """Let only these roles use an API. Example: Depends(allow("accountant"))"""

    def check(user: User = Depends(get_current_user)) -> User:
        if user.role.name not in roles:
            raise HTTPException(403, "Your role cannot do this")
        return user

    return check
