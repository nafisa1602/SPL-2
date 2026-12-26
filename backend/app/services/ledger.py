"""The cost ledger: every actual cost of every order is saved through this file.

Other modules call save_cost() when something costs money, for example when
material is issued. The actual cost of an order is then always up to date.
"""

from datetime import date
from decimal import Decimal

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.cost import CostType, OrderCostEntry
from app.models.order import Order
from app.services.costing import round_money

COST_TYPES = {  # name: group
    "fabric": "material",
    "trim": "material",
    "packing": "material",
    "labour": "making",
    "washing": "making",
    "overhead": "overhead",
    "freight": "commercial",
    "port": "commercial",
    "clearing": "commercial",
    "bank_charge": "commercial",
    "interest": "commercial",
    "tax": "commercial",
    "late_fine": "incident",
    "accident": "incident",
    "air_freight": "incident",
    "other_incident": "incident",
}


class LedgerError(ValueError):
    """The cost cannot be saved. The message says why."""


def add_cost_types(db: Session):
    """Fill the cost_types table. Safe to run again."""
    existing = set(db.scalars(select(CostType.name)))
    db.add_all(
        CostType(name=name, cost_group=group)
        for name, group in COST_TYPES.items()
        if name not in existing
    )
    db.commit()


def save_cost(
    db: Session,
    *,
    order_id: int,
    cost_type: str,
    amount_bdt: Decimal,
    cost_date: date,
    source,
    note: str | None = None,
) -> OrderCostEntry:
    """Save one actual cost of an order, in BDT.

    source is the row that caused the cost, for example a StockMovement.
    If the same source is saved again, its old cost is replaced, so correcting
    a mistake never counts the cost twice. A minus amount gives money back,
    for example when material returns to the store.

    The caller commits, so the cost and its source are saved together or not at all.
    """
    order = db.get(Order, order_id)
    if order is None:
        raise LedgerError("Order not found")
    if order.status in ("closed", "cancelled"):
        raise LedgerError(f"This order is {order.status}, so its cost cannot change")
    amount = round_money(amount_bdt)
    if amount == 0:
        raise LedgerError("The cost cannot be zero")
    type_id = db.scalar(select(CostType.id).where(CostType.name == cost_type))
    if type_id is None:
        raise LedgerError(f"Unknown cost type: {cost_type}")

    db.flush()  # a new source row gets its id here
    key = {
        "order_id": order_id,
        "cost_type_id": type_id,
        "source_table": source.__tablename__,
        "source_id": source.id,
    }
    entry = db.scalar(select(OrderCostEntry).filter_by(**key))
    if entry is None:
        entry = OrderCostEntry(**key)
        db.add(entry)
    entry.amount_bdt = amount
    entry.cost_date = cost_date
    entry.note = note
    db.flush()
    return entry


def actual_cost(db: Session, order_id: int) -> dict:
    """The actual cost of an order: the total, and the total of each cost group."""
    rows = db.execute(
        select(CostType.cost_group, func.sum(OrderCostEntry.amount_bdt))
        .join(OrderCostEntry, OrderCostEntry.cost_type_id == CostType.id)
        .where(OrderCostEntry.order_id == order_id)
        .group_by(CostType.cost_group)
    )
    groups = {group: round_money(amount) for group, amount in rows}
    return {"total_bdt": sum(groups.values(), Decimal("0.00")), "groups": groups}
