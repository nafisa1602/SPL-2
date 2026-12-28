"""Builds a costing sheet for an order. The formulas themselves are in costing.py."""

from decimal import Decimal

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.costing import CostingLine, OrderCosting
from app.models.order import BomItem, Material, Order
from app.schemas.costing import SheetInput
from app.services.costing import (
    PIECES_PER_DOZEN,
    cm_per_piece_from_smv,
    line_cost,
    planned_result,
    quantity_from_dozen,
    quantity_from_piece,
    round_money,
    washed_quantity,
)

CAN_EDIT = ("draft", "returned")  # a submitted or approved sheet is locked
BEFORE_CONFIRMED = ("inquiry", "costed")


class SheetError(ValueError):
    """The sheet cannot be saved. The message says why."""


def total_pieces(order: Order) -> int:
    return sum(item.pieces for item in order.items)


def price_choices(unit_name: str) -> list[str]:
    """How a material may be priced. The first choice is the usual one."""
    unit = unit_name.lower()
    if unit in ("yard", "kg"):
        return [unit]
    if unit == "dozen":
        return ["dozen", "piece"]
    return ["piece", "dozen"]


def quantity_to_book(item: BomItem, pieces: int) -> Decimal:
    """Material to buy for the whole order (CR-01, CR-03, CR-19)."""
    if item.consumption_basis == "per_dozen":
        quantity = quantity_from_dozen(item.consumption, pieces)
    else:
        quantity = quantity_from_piece(item.consumption, pieces)
    if item.material.unit.name.lower() == "dozen":
        quantity *= PIECES_PER_DOZEN  # the sheet counts in pieces, never in dozens
    return washed_quantity(quantity, item.shrinkage_percent)


def lines_from_bom(order: Order) -> list[dict]:
    """The starting lines of a new sheet: everything except the prices."""
    pieces = total_pieces(order)
    lines = []
    for item in order.style.bom_items:
        choices = price_choices(item.material.unit.name)
        lines.append(
            {
                "material_id": item.material_id,
                "description": item.material.name,
                "category": item.material.category,
                "quantity": quantity_to_book(item, pieces).quantize(Decimal("0.001")),
                "shrinkage_percent": item.shrinkage_percent,
                "price_basis": choices[0],
                "price_choices": choices,
            }
        )
    return lines


def line_amount(line: CostingLine) -> Decimal:
    """Cost of one line, not rounded (CR-04)."""
    return line_cost(line.quantity, line.price, priced_per_dozen=line.price_basis == "dozen")


def sheet_result(sheet: OrderCosting) -> dict:
    """Planned cost and profit of a sheet, saved or not."""
    if sheet.cm_method == "smv":
        cm_per_dozen = PIECES_PER_DOZEN * cm_per_piece_from_smv(
            sheet.smv, sheet.cost_per_minute, sheet.efficiency_percent
        )
    else:
        cm_per_dozen = sheet.cm_per_dozen
    return planned_result(
        pieces=sheet.pieces,
        unit_price=sheet.unit_price,
        material_cost=sum((line_amount(line) for line in sheet.lines), Decimal(0)),
        wash_per_dozen=sheet.wash_per_dozen,
        cm_per_dozen=cm_per_dozen,
        additional_percent=sheet.additional_percent,
    )


def fill_sheet(db: Session, sheet: OrderCosting, order: Order, data: SheetInput):
    """Put the user's values on the sheet and calculate it. Saves nothing."""
    sheet.pieces = total_pieces(order)
    if sheet.pieces == 0:
        raise SheetError("This order has no pieces yet")
    sheet.unit_price = order.unit_price
    # Taka needs no exchange rate.
    sheet.exchange_rate_used = Decimal(1) if order.currency == "BDT" else data.exchange_rate_used
    sheet.wash_per_dozen = data.wash_per_dozen
    sheet.additional_percent = data.additional_percent

    by_smv = data.cm_method == "smv"
    if by_smv and order.style.smv is None:
        raise SheetError("This style has no SMV. Add it to the style, or use a rate per dozen")
    sheet.cm_method = data.cm_method
    sheet.smv = order.style.smv if by_smv else None
    sheet.cost_per_minute = data.cost_per_minute if by_smv else None
    sheet.efficiency_percent = data.efficiency_percent if by_smv else None
    sheet.cm_per_dozen = None if by_smv else data.cm_per_dozen

    lines = []
    for row in data.lines:
        if row.material_id is not None:
            material = db.get(Material, row.material_id)
            if material is None:
                raise SheetError(f"Material not found: {row.description}")
            choices = price_choices(material.unit.name)
            if row.price_basis not in choices:
                raise SheetError(f"{material.name} can be priced per {' or '.join(choices)}")
        line = CostingLine(**row.model_dump())
        line.amount = round_money(line_amount(line))
        lines.append(line)
    sheet.lines = lines

    result = sheet_result(sheet)
    sheet.planned_cost = result["planned_cost"]
    sheet.planned_profit = result["planned_profit"]


def check_order_is_open(order: Order):
    if order.status not in BEFORE_CONFIRMED:
        raise SheetError("The costing cannot change after the order is confirmed or cancelled")


def next_version(db: Session, order: Order) -> int:
    """The number for a new sheet. Only one sheet can be in progress at a time."""
    in_progress = db.scalar(
        select(OrderCosting.version).where(
            OrderCosting.order_id == order.id, OrderCosting.status != "approved"
        )
    )
    if in_progress is not None:
        raise SheetError(f"Version {in_progress} is not approved yet. Change that one instead")
    last = db.scalar(
        select(func.max(OrderCosting.version)).where(OrderCosting.order_id == order.id)
    )
    return (last or 0) + 1
