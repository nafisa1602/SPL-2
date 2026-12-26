"""Connects the app to the database."""

from sqlalchemy import create_engine, event
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.config import settings

engine = create_engine(settings.database_url)
SessionLocal = sessionmaker(engine)


class Base(DeclarativeBase):
    """Every table class inherits from this."""


if engine.dialect.name == "sqlite":
    # SQLite ignores foreign keys unless we switch them on.
    @event.listens_for(engine, "connect")
    def turn_on_foreign_keys(connection, _):
        connection.execute("PRAGMA foreign_keys=ON")


def get_db():
    """Give one request its own database session and close it afterwards."""
    db: Session = SessionLocal()
    try:
        yield db
    finally:
        db.close()
