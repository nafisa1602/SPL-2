"""Alembic runs this file for every migration command."""

from alembic import context
from sqlalchemy import create_engine

from app import models  # noqa: F401  (loads every table)
from app.config import settings
from app.database import Base


def show_step(ctx, step, heads, run_args):
    print(f"Database: {'added' if step.is_upgrade else 'removed'} {step.up_revision_id}")


# A separate connection, because SQLite must not check foreign keys while a table is rebuilt.
engine = create_engine(settings.database_url)
with engine.connect() as connection:
    context.configure(
        connection=connection,
        target_metadata=Base.metadata,
        render_as_batch=True,  # SQLite cannot change a column, so Alembic rebuilds the table
        on_version_apply=show_step,
    )
    with context.begin_transaction():
        context.run_migrations()
engine.dispose()
