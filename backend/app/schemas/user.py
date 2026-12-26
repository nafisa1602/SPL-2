"""What the user APIs receive and send back."""

from pydantic import BaseModel, EmailStr, Field

from app.models.user import User


class UserCreate(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    email: EmailStr
    phone: str | None = Field(default=None, max_length=20)
    password: str = Field(min_length=8, max_length=128)
    role: str = Field(examples=["merchandiser"])


class UserUpdate(BaseModel):
    """Send only what should change."""

    name: str | None = Field(default=None, min_length=1, max_length=120)
    role: str | None = None
    is_active: bool | None = None


class UserOut(BaseModel):
    """What we send back. The password hash is left out on purpose."""

    id: int
    name: str
    email: str
    role: str
    is_active: bool

    @classmethod
    def from_user(cls, user: User):
        return cls(
            id=user.id, name=user.name, email=user.email, role=user.role.name, is_active=user.is_active
        )
