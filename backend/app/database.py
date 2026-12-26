"""Connects the app to the database."""

from sqlalchemy import MetaData, create_engine, event
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.config import settings

engine = create_engine(settings.database_url)
SessionLocal = sessionmaker(engine)


# Gives every key and unique rule a clear name, so a later migration can find and change it.
NAMES = {
    "pk": "pk_%(table_name)s",
    "fk": "fk_%(table_name)s_%(column_0_N_name)s",
    "uq": "uq_%(table_name)s_%(column_0_N_name)s",
    "ix": "ix_%(table_name)s_%(column_0_N_name)s",
}


class Base(DeclarativeBase):
    """Every table class inherits from this."""

    metadata = MetaData(naming_convention=NAMES)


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
