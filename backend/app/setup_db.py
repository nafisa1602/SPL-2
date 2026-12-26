"""Creates the tables, the roles and the first administrator.

Run once:  python -m app.setup_db
"""

from getpass import getpass

from pydantic import EmailStr, TypeAdapter
from sqlalchemy import select
from sqlalchemy.orm import Session

from app import models  # noqa: F401  (loads every table)
from app.database import Base, SessionLocal, engine
from app.models.user import ROLES, Role, User
from app.security import hash_password


def add_roles(db: Session):
    existing = set(db.scalars(select(Role.name)))
    db.add_all(Role(name=name) for name in ROLES if name not in existing)
    db.commit()


def add_admin(db: Session, name: str, email: str, password: str):
    role = db.scalar(select(Role).where(Role.name == "administrator"))
    db.add(User(name=name, email=email.lower(), password_hash=hash_password(password), role=role))
    db.commit()


def main():
    Base.metadata.create_all(engine)
    with SessionLocal() as db:
        add_roles(db)
        if db.scalar(select(User).limit(1)):
            print("Tables are ready. An administrator already exists.")
            return
        print("Create the first administrator")
        name = input("Name: ").strip()
        email = TypeAdapter(EmailStr).validate_python(input("Email: ").strip())
        password = getpass("Password (at least 8 characters, hidden while typing): ")
        if len(password) < 8:
            raise SystemExit("Password is too short. Run this again.")
        add_admin(db, name, email, password)
        print("Done. You can log in now.")


if __name__ == "__main__":
    main()
