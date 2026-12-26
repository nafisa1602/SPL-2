"""FR-11.1 and FR-11.2: one cost record for every actual cost, updated at once."""

from datetime import date
from decimal import Decimal as D

import pytest
from sqlalchemy import func, select

from app.database import SessionLocal
from app.models.cost import CostType, OrderCostEntry
from app.models.order import Client, Material, Order, Style, Unit
from app.models.purchase import StockMovement
from app.services.ledger import COST_TYPES, LedgerError, actual_cost, add_cost_types, save_cost

TODAY = date(2027, 1, 20)


@pytest.fixture
def db(web):
    with SessionLocal() as session:
        add_cost_types(session)
        yield session


@pytest.fixture
def order(db):
    client = Client(company_name="Demo Buyer", country="Germany")
    style = Style(style_no="T-1", description="Trouser")
    db.add_all([client, style])
    db.flush()
    row = Order(
        order_no="O-1", client_id=client.id, style_id=style.id, unit_price=5, currency="USD",
        delivery_date=TODAY, status="in_production", created_by=1,
    )
    db.add(row)
    db.commit()
    return row


@pytest.fixture
def issue(db, order):
    """100 yards of fabric issued to the order. Not saved yet, like in a real request."""
    unit = Unit(name="yard")
    db.add(unit)
    db.flush()
    material = Material(name="Denim", category="fabric", unit_id=unit.id)
    db.add(material)
    db.flush()
    row = StockMovement(
        material_id=material.id, order_id=order.id, movement_type="issued",
        quantity=-100, unit_cost=D("250"), created_by=1,
    )
    db.add(row)
    return row


def save(db, order, source, amount="25000", cost_type="fabric"):
    return save_cost(
        db, order_id=order.id, cost_type=cost_type, amount_bdt=D(amount), cost_date=TODAY, source=source
    )


def test_a_cost_reaches_the_order_at_once(db, order, issue):
    save(db, order, issue)
    save(db, order, order, "3600.005", "labour")
    assert actual_cost(db, order.id) == {
        "total_bdt": D("28600.01"),
        "groups": {"material": D("25000.00"), "making": D("3600.01")},
    }


def test_an_entry_points_back_to_its_source(db, order, issue):
    entry = save(db, order, issue)
    assert (entry.source_table, entry.source_id) == ("stock_movements", issue.id)


def test_saving_the_same_source_again_replaces_the_cost(db, order, issue):
    save(db, order, issue, "25000")
    save(db, order, issue, "24000")
    assert actual_cost(db, order.id)["total_bdt"] == D("24000.00")
    assert db.scalar(select(func.count(OrderCostEntry.id))) == 1


def test_a_minus_cost_gives_money_back(db, order, issue):
    save(db, order, issue)
    save(db, order, order, "-5000")
    assert actual_cost(db, order.id)["total_bdt"] == D("20000.00")


def test_cost_and_source_are_saved_together_or_not_at_all(db, order, issue):
    order_id = order.id
    save(db, order, issue)
    db.rollback()  # the request failed
    assert actual_cost(db, order_id)["total_bdt"] == 0
    assert db.scalar(select(func.count(StockMovement.id))) == 0


@pytest.mark.parametrize("status", ["closed", "cancelled"])
def test_a_finished_order_cannot_get_new_costs(db, order, issue, status):
    order.status = status
    with pytest.raises(LedgerError, match=status):
        save(db, order, issue)


@pytest.mark.parametrize(("amount", "cost_type"), [("0.001", "fabric"), ("10", "coffee")])
def test_a_wrong_cost_is_refused(db, order, issue, amount, cost_type):
    with pytest.raises(LedgerError):
        save(db, order, issue, amount, cost_type)


def test_an_unknown_order_is_refused(db, order, issue):
    with pytest.raises(LedgerError, match="not found"):
        save_cost(db, order_id=999, cost_type="fabric", amount_bdt=D(1), cost_date=TODAY, source=issue)


def test_cost_types_are_added_only_once(db):
    add_cost_types(db)
    assert db.scalar(select(func.count(CostType.id))) == len(COST_TYPES)


def test_the_api_shows_costs_only_to_the_right_roles(web, add_user, db, order, issue):
    save(db, order, issue)
    db.commit()
    url = f"/orders/{order.id}/costs"
    reply = web.get(url, headers=add_user("accountant")).json()
    assert (reply["order_no"], reply["total_bdt"]) == ("O-1", "25000.00")
    assert reply["entries"][0]["source_table"] == "stock_movements"
    assert web.get(url, headers=add_user("store_officer")).status_code == 403
    assert web.get("/orders/999/costs", headers=add_user("management")).status_code == 404
