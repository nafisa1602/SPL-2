"""Login."""

from fastapi import APIRouter, Depends, HTTPException
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.user import User
from app.schemas.user import UserOut
from app.security import check_password, create_token, get_current_user

router = APIRouter(prefix="/auth", tags=["login"])


@router.post("/login")
def login(form: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)):
    """Check email and password, then give a token. Type the email in "username"."""
    user = db.scalar(select(User).where(User.email == form.username.strip().lower()))
    # One message for every failure, so nobody can find out which emails exist.
    if user is None or not check_password(form.password, user.password_hash) or not user.is_active:
        raise HTTPException(401, "Wrong email or password")
    return {"access_token": create_token(user), "token_type": "bearer"}


@router.get("/me", response_model=UserOut)
def me(user: User = Depends(get_current_user)):
    """Who am I?"""
    return UserOut.from_user(user)
