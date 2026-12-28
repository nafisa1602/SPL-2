"""Costing calculator and the costing sheets of an order."""

from decimal import Decimal

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.costing import OrderCosting
from app.models.order import Order
from app.models.user import User
from app.schemas.costing import (
    CostingInput,
    KnitInput,
    KnitOut,
    ResultOut,
    SheetInput,
    SheetOut,
    StartOut,
)
from app.security import allow
from app.services import audit
from app.services.costing import (
    knit_kg_per_dozen,
    planned_result,
    quantity_from_dozen,
    washed_quantity,
)
from app.services.costing_sheet import (
    CAN_EDIT,
    SheetError,
    check_order_is_open,
    fill_sheet,
    lines_from_bom,
    next_version,
    sheet_result,
    total_pieces,
)

router = APIRouter(tags=["costing"])
can_see = Depends(allow("merchandiser", "management", "accountant"))  # roles that may see profit
can_prepare = allow("merchandiser")


def find_order(order_id: int, db: Session = Depends(get_db)) -> Order:
    order = db.get(Order, order_id)
    if order is None:
        raise HTTPException(404, "Order not found")
    return order


def find_sheet(costing_id: int, db: Session = Depends(get_db)) -> OrderCosting:
    sheet = db.get(OrderCosting, costing_id)
    if sheet is None:
        raise HTTPException(404, "Costing sheet not found")
    return sheet


def sheet_out(sheet: OrderCosting) -> dict:
    values = {name: getattr(sheet, name) for name in SheetOut.model_fields if name != "result"}
    return {**values, "result": sheet_result(sheet)}


def for_audit(sheet: OrderCosting) -> dict:
    return SheetOut.model_validate(sheet_out(sheet)).model_dump(mode="json")


@router.post("/costing/calculate", dependencies=[can_see])
def calculate(data: CostingInput):
    """Show the planned cost and profit of an order."""
    return planned_result(**data.model_dump())


@router.post("/costing/knit-fabric", response_model=KnitOut, dependencies=[can_see])
def knit_fabric(data: KnitInput):
    """Knit fabric to book, worked out from the garment's measurements."""
    sizes = data.model_dump(exclude={"pieces", "shrinkage_percent"})
    per_dozen = knit_kg_per_dozen(**sizes)
    quantity = washed_quantity(quantity_from_dozen(per_dozen, data.pieces), data.shrinkage_percent)
    three_places = Decimal("0.001")
    return {
        "kg_per_dozen": per_dozen.quantize(three_places),
        "quantity": quantity.quantize(three_places),
    }


@router.get("/orders/{order_id}/costings/start", response_model=StartOut, dependencies=[can_see])
def start_sheet(order: Order = Depends(find_order)):
    """The lines of a new sheet, made from the style's BOM. Saves nothing."""
    return {
        "pieces": total_pieces(order),
        "unit_price": order.unit_price,
        "currency": order.currency,
        "smv": order.style.smv,
        "lines": lines_from_bom(order),
    }


@router.post("/orders/{order_id}/costings/preview", response_model=ResultOut, dependencies=[can_see])
def preview_sheet(
    data: SheetInput, order: Order = Depends(find_order), db: Session = Depends(get_db)
):
    """Calculate a sheet while it is being filled in. Saves nothing."""
    sheet = OrderCosting()
    try:
        fill_sheet(db, sheet, order, data)
    except SheetError as error:
        raise HTTPException(422, str(error))
    return sheet_result(sheet)


@router.get("/orders/{order_id}/costings", response_model=list[SheetOut], dependencies=[can_see])
def list_sheets(order: Order = Depends(find_order), db: Session = Depends(get_db)):
    """Every version of the order's costing sheet, newest first."""
    rows = db.scalars(
        select(OrderCosting)
        .where(OrderCosting.order_id == order.id)
        .order_by(OrderCosting.version.desc())
    )
    return [sheet_out(row) for row in rows]


@router.post("/orders/{order_id}/costings", response_model=SheetOut, status_code=201)
def create_sheet(
    data: SheetInput,
    order: Order = Depends(find_order),
    db: Session = Depends(get_db),
    user: User = Depends(can_prepare),
):
    """Save a new version as a draft."""
    try:
        check_order_is_open(order)
        sheet = OrderCosting(order_id=order.id, version=next_version(db, order), created_by=user.id)
    except SheetError as error:
        raise HTTPException(409, str(error))
    try:
        fill_sheet(db, sheet, order, data)
    except SheetError as error:
        raise HTTPException(422, str(error))
    db.add(sheet)
    try:
        db.flush()
    except IntegrityError:  # two people saved at the same moment
        db.rollback()
        raise HTTPException(409, "Someone else just saved this version. Please reload")
    audit.record(db, user.id, "create", sheet, None, for_audit(sheet))
    db.commit()
    return sheet_out(sheet)


@router.put("/costings/{costing_id}", response_model=SheetOut)
def change_sheet(
    data: SheetInput,
    sheet: OrderCosting = Depends(find_sheet),
    db: Session = Depends(get_db),
    user: User = Depends(can_prepare),
):
    """Change a draft or returned sheet."""
    if sheet.status not in CAN_EDIT:
        raise HTTPException(409, f"This sheet is {sheet.status}, so it cannot change")
    old = for_audit(sheet)
    try:
        check_order_is_open(sheet.order)
    except SheetError as error:
        raise HTTPException(409, str(error))
    try:
        fill_sheet(db, sheet, sheet.order, data)
    except SheetError as error:
        db.rollback()
        raise HTTPException(422, str(error))
    db.flush()
    audit.record(db, user.id, "update", sheet, old, for_audit(sheet))
    db.commit()
    return sheet_out(sheet)
