"""1.1 Login and user management."""

from sqlalchemy import JSON, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base
from app.models.types import ID, Code, CreatedAt, Name

ROLES = [
    "administrator",
    "management",
    "merchandiser",
    "store_officer",
    "production_officer",
    "commercial_officer",
    "accountant",
    "client",
]


class Role(Base):
    __tablename__ = "roles"

    id: Mapped[ID]
    name: Mapped[Code] = mapped_column(unique=True)


class User(Base):
    __tablename__ = "users"

    id: Mapped[ID]
    name: Mapped[Name]
    email: Mapped[str] = mapped_column(String(254), unique=True)
    phone: Mapped[str | None] = mapped_column(String(20))
    password_hash: Mapped[str] = mapped_column(String(255))
    role_id: Mapped[int] = mapped_column(ForeignKey("roles.id"))
    client_id: Mapped[int | None] = mapped_column(ForeignKey("clients.id"))  # only for role "client"
    is_active: Mapped[bool] = mapped_column(default=True)
    created_at: Mapped[CreatedAt]

    role: Mapped[Role] = relationship()


class AuditLog(Base):
    """Who changed what, and when. Rows are only added, never edited."""

    __tablename__ = "audit_logs"

    id: Mapped[ID]
    user_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"))
    action: Mapped[str] = mapped_column(String(10))  # create, update, delete
    table_name: Mapped[Code]
    record_id: Mapped[int]
    old_value: Mapped[dict | None] = mapped_column(JSON)
    new_value: Mapped[dict | None] = mapped_column(JSON)
    created_at: Mapped[CreatedAt]
