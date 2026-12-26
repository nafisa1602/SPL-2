"""The actual cost of an order."""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.cost import CostType, OrderCostEntry
from app.models.order import Order
from app.schemas.cost import CostEntryOut, OrderCostOut
from app.security import allow
from app.services.ledger import actual_cost

router = APIRouter(tags=["actual cost"])


# Only roles that may see cost and profit.
@router.get(
    "/orders/{order_id}/costs",
    response_model=OrderCostOut,
    dependencies=[Depends(allow("merchandiser", "management", "accountant"))],
)
def order_costs(order_id: int, db: Session = Depends(get_db)):
    """Total actual cost, the total of each group, and every entry behind it."""
    order = db.get(Order, order_id)
    if order is None:
        raise HTTPException(404, "Order not found")
    rows = db.execute(
        select(OrderCostEntry, CostType)
        .join(CostType, OrderCostEntry.cost_type_id == CostType.id)
        .where(OrderCostEntry.order_id == order_id)
        .order_by(OrderCostEntry.cost_date, OrderCostEntry.id)
    )
    entries = [
        CostEntryOut(
            cost_type=kind.name,
            cost_group=kind.cost_group,
            cost_date=entry.cost_date,
            amount_bdt=entry.amount_bdt,
            source_table=entry.source_table,
            source_id=entry.source_id,
            note=entry.note,
        )
        for entry, kind in rows
    ]
    return OrderCostOut(order_no=order.order_no, entries=entries, **actual_cost(db, order_id))
