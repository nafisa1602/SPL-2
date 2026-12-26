"""The administrator manages users here."""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.user import AuditLog, Role, User
from app.schemas.user import UserCreate, UserOut, UserUpdate
from app.security import allow, hash_password
from app.services import audit

router = APIRouter(tags=["users"])


def find_role(db: Session, name: str) -> Role:
    # Client accounts need a client company, so they come later with online orders.
    role = db.scalar(select(Role).where(Role.name == name))
    if role is None or name == "client":
        raise HTTPException(422, "Unknown role")
    return role


@router.post("/users", response_model=UserOut, status_code=201)
def create_user(
    data: UserCreate,
    db: Session = Depends(get_db),
    admin: User = Depends(allow("administrator")),
):
    email = data.email.lower()
    if db.scalar(select(User).where(User.email == email)):
        raise HTTPException(409, "This email is already used")
    user = User(
        name=data.name,
        email=email,
        phone=data.phone,
        password_hash=hash_password(data.password),
        role=find_role(db, data.role),
    )
    db.add(user)
    db.flush()  # gives the user an id, but does not save yet
    audit.record(db, admin.id, "create", user, None, UserOut.from_user(user).model_dump())
    db.commit()  # saves the user and the audit row together
    return UserOut.from_user(user)


@router.get("/users", response_model=list[UserOut])
def list_users(db: Session = Depends(get_db), _: User = Depends(allow("administrator"))):
    return [UserOut.from_user(user) for user in db.scalars(select(User).order_by(User.id))]


@router.patch("/users/{user_id}", response_model=UserOut)
def update_user(
    user_id: int,
    data: UserUpdate,
    db: Session = Depends(get_db),
    admin: User = Depends(allow("administrator")),
):
    user = db.get(User, user_id)
    if user is None:
        raise HTTPException(404, "User not found")
    if user.id == admin.id and (data.is_active is False or data.role not in (None, "administrator")):
        raise HTTPException(409, "You cannot remove your own administrator access")
    old = UserOut.from_user(user).model_dump()
    if data.name is not None:
        user.name = data.name
    if data.role is not None:
        user.role = find_role(db, data.role)
    if data.is_active is not None:
        user.is_active = data.is_active
    db.flush()
    audit.record(db, admin.id, "update", user, old, UserOut.from_user(user).model_dump())
    db.commit()
    return UserOut.from_user(user)


@router.get("/audit-logs")
def list_audit_logs(
    db: Session = Depends(get_db),
    _: User = Depends(allow("administrator", "management")),
):
    """The latest 100 changes. There is no API to edit or delete them."""
    rows = db.scalars(select(AuditLog).order_by(AuditLog.id.desc()).limit(100))
    return [
        {
            "user_id": row.user_id,
            "action": row.action,
            "table": row.table_name,
            "record_id": row.record_id,
            "old": row.old_value,
            "new": row.new_value,
            "time": row.created_at,
        }
        for row in rows
    ]
