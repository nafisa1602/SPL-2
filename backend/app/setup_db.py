"""Creates the tables, the roles, the cost types and the first administrator.

Run it the first time, and again after pulling new migrations:  python -m app.setup_db
"""

from getpass import getpass
from pathlib import Path

from alembic import command
from alembic.config import Config
from pydantic import EmailStr, TypeAdapter
from sqlalchemy import inspect, select
from sqlalchemy.orm import Session

from app.database import SessionLocal, engine
from app.models.user import ROLES, Role, User
from app.security import hash_password
from app.services.ledger import add_cost_types

ALEMBIC = Config(Path(__file__).resolve().parents[1] / "alembic.ini")


def update_tables():
    """Run every migration that this database has not had yet."""
    tables = inspect(engine).get_table_names()
    if "users" in tables and "alembic_version" not in tables:
        raise SystemExit(
            "This database is older than the migrations. "
            "Delete it (cost_runner.db if you use SQLite) and run this again."
        )
    command.upgrade(ALEMBIC, "head")


def add_roles(db: Session):
    existing = set(db.scalars(select(Role.name)))
    db.add_all(Role(name=name) for name in ROLES if name not in existing)
    db.commit()


def add_admin(db: Session, name: str, email: str, password: str):
    role = db.scalar(select(Role).where(Role.name == "administrator"))
    db.add(User(name=name, email=email.lower(), password_hash=hash_password(password), role=role))
    db.commit()


def main():
    update_tables()
    with SessionLocal() as db:
        add_roles(db)
        add_cost_types(db)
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
