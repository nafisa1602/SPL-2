"""The migrations must build exactly the tables that the models describe."""

import pytest
from alembic import command
from sqlalchemy import inspect
from sqlalchemy.exc import IntegrityError

from app.database import Base, engine
from app.models.costing import OrderCosting
from app.setup_db import ALEMBIC


@pytest.fixture
def migrated():
    """An empty database, built by the migrations and removed afterwards."""
    Base.metadata.drop_all(engine)
    command.upgrade(ALEMBIC, "head")
    yield
    command.downgrade(ALEMBIC, "base")


def test_migrations_match_the_models(migrated):
    command.check(ALEMBIC)  # fails if someone changed a model but forgot the migration


def test_migrations_can_be_undone(migrated):
    command.downgrade(ALEMBIC, "base")
    assert set(inspect(engine).get_table_names()) <= {"alembic_version"}


@pytest.mark.parametrize(
    "values",
    [
        {"cm_method": "per_dozen"},  # no price per dozen
        {"cm_method": "smv", "smv": 12, "cost_per_minute": 1},  # no efficiency
        {"cm_method": "smv", "smv": 12, "cost_per_minute": 1, "efficiency_percent": 0},
        {"cm_method": "guess", "cm_per_dozen": 13},  # unknown method
    ],
)
def test_costing_sheet_needs_the_values_of_its_cm_method(migrated, values):
    sheet = {
        "order_id": 1, "version": 1, "unit_price": 5, "pieces": 100, "wash_per_dozen": 0,
        "additional_percent": 0, "exchange_rate_used": 120, "planned_cost": 0,
        "planned_profit": 0, "status": "draft", "created_by": 1,
    }
    with engine.connect() as db, pytest.raises(IntegrityError, match="order_costings_cm_values"):
        db.execute(OrderCosting.__table__.insert().values(**sheet, **values))
