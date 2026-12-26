"""Costing formulas. Plain functions only: no database and no web code here.

Money uses Decimal, not float, because float makes small errors
(0.1 + 0.2 gives 0.30000000000000004).
"""

from decimal import ROUND_HALF_UP, Decimal

PIECES_PER_DOZEN = Decimal(12)


def round_money(amount: Decimal) -> Decimal:
    """Round to 2 decimal places. Use it only for showing a result."""
    return amount.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def quantity_from_dozen(per_dozen: Decimal, pieces: int) -> Decimal:
    """Material needed when consumption is given per dozen garments.

    Example: 13.20 yards per dozen for 7,891 pieces is about 8,680 yards.
    """
    return per_dozen * pieces / PIECES_PER_DOZEN


def quantity_from_piece(per_piece: Decimal, pieces: int) -> Decimal:
    """Material needed when consumption is given per garment.

    Example: 1.05 labels per garment (5% extra) for 7,891 pieces.
    """
    return per_piece * pieces


def line_cost(quantity: Decimal, price: Decimal, priced_per_dozen: bool = False) -> Decimal:
    """Cost of one line. If the price is for a dozen, change quantity to dozens first."""
    if priced_per_dozen:
        quantity = quantity / PIECES_PER_DOZEN
    return quantity * price


def additional_charge(percent: Decimal, order_value: Decimal) -> Decimal:
    """Extra charge taken as a percentage of the order value."""
    return order_value * percent / 100


def planned_result(
    pieces: int,
    unit_price: Decimal,
    material_cost: Decimal,
    wash_per_dozen: Decimal,
    cm_per_dozen: Decimal,
    additional_percent: Decimal,
) -> dict:
    """Compare the planned cost of an order with its value."""
    order_value = pieces * unit_price
    washing = line_cost(Decimal(pieces), wash_per_dozen, priced_per_dozen=True)
    cm = line_cost(Decimal(pieces), cm_per_dozen, priced_per_dozen=True)
    additional = additional_charge(additional_percent, order_value)

    planned_cost = material_cost + washing + cm + additional
    profit = order_value - planned_cost

    return {
        "order_value": round_money(order_value),
        "planned_cost": round_money(planned_cost),
        "planned_profit": round_money(profit),
        "is_loss": profit < 0,
    }
