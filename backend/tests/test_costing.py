"""Checks our formulas against a sample costing sheet for 7,891 trousers."""

from decimal import Decimal as D

from app.services.costing import (
    line_cost,
    planned_result,
    quantity_from_dozen,
    quantity_from_piece,
    round_money,
)

PIECES = 7891


def trims_cost() -> D:
    """All trims and accessories on the sheet."""
    dozen_priced = [  # (use per garment, price per dozen)
        ("1.05", "0.25"),  # main label
        ("1.03", "0.30"),  # hangtag
        ("1.03", "0.18"),  # waist tag
        ("1.03", "0.07"),  # certification tag
        ("1.05", "0.16"),  # care label
        ("1.03", "0.10"),  # price sticker
        ("1.03", "0.05"),  # poly sticker
        ("1.03", "0.30"),  # poly bag
        ("1", "0.80"),  # sewing thread, priced per dozen garments
        ("1", "0.70"),  # carton, priced per dozen garments
    ]
    total = sum(
        line_cost(quantity_from_piece(D(use), PIECES), D(price), priced_per_dozen=True)
        for use, price in dozen_priced
    )
    total += line_cost(quantity_from_dozen(D("3.85"), PIECES), D("0.54"))  # pocketing
    total += line_cost(quantity_from_dozen(D("9.50"), PIECES), D("0.03"))  # elastic
    total += line_cost(D(800), D("0.75"), priced_per_dozen=True)  # carton stickers
    total += D("50.00")  # others
    return total


def fabric_cost() -> D:
    return line_cost(quantity_from_dozen(D("13.20"), PIECES), D("2.35"))


def result_at(unit_price: str) -> dict:
    return planned_result(
        pieces=PIECES,
        unit_price=D(unit_price),
        material_cost=fabric_cost() + trims_cost(),
        wash_per_dozen=D("4.50"),
        cm_per_dozen=D("13.00"),
        additional_percent=D("7"),
    )


def test_fabric_matches_the_sheet():
    assert round(quantity_from_dozen(D("13.20"), PIECES)) == 8680
    assert round_money(fabric_cost()) == D("20398.24")


def test_order_is_a_loss_at_4_75():
    result = result_at("4.75")
    assert result["order_value"] == D("37482.25")
    assert abs(result["planned_cost"] - D("38131.00")) <= D("0.01")
    assert abs(result["planned_profit"] - D("-648.75")) <= D("0.01")
    assert result["is_loss"] is True


def test_order_makes_profit_at_5_00():
    assert result_at("5.00")["is_loss"] is False
