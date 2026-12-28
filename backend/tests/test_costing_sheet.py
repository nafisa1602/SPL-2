"""The costing sheet of an order: built from the BOM, calculated, saved and changed."""

from datetime import date, timedelta
from decimal import Decimal as D

import pytest
from sqlalchemy import select

from app.database import SessionLocal
from app.models.costing import OrderCosting
from app.models.order import Order
from app.models.user import AuditLog
from app.services.costing import cm_per_piece_from_smv, knit_kg_per_dozen, washed_quantity

PIECES = 7891
BOM = [  # name, category, unit, use, basis of use, price, price basis
    ("Denim", "fabric", "yard", "13.20", "per_dozen", "2.35", "yard"),
    ("Pocketing", "fabric", "yard", "3.85", "per_dozen", "0.54", "yard"),
    ("Elastic", "trim", "yard", "9.50", "per_dozen", "0.03", "yard"),
    ("Main label", "trim", "piece", "1.05", "per_piece", "0.25", "dozen"),
    ("Hangtag", "trim", "piece", "1.03", "per_piece", "0.30", "dozen"),
    ("Waist tag", "trim", "piece", "1.03", "per_piece", "0.18", "dozen"),
    ("Certification tag", "trim", "piece", "1.03", "per_piece", "0.07", "dozen"),
    ("Care label", "trim", "piece", "1.05", "per_piece", "0.16", "dozen"),
    ("Price sticker", "trim", "piece", "1.03", "per_piece", "0.10", "dozen"),
    ("Poly sticker", "packing", "piece", "1.03", "per_piece", "0.05", "dozen"),
    ("Poly bag", "packing", "piece", "1.03", "per_piece", "0.30", "dozen"),
    ("Sewing thread", "trim", "piece", "1", "per_piece", "0.80", "dozen"),
    ("Carton", "packing", "piece", "1", "per_piece", "0.70", "dozen"),
]
OTHER = [
    {"description": "Carton stickers", "quantity": 800, "price": "0.75", "price_basis": "dozen"},
    {"description": "Others", "quantity": 1, "price": "50", "price_basis": "piece"},
]


@pytest.fixture
def make_order(web, login):
    """make_order(bom) saves the materials, a style and an order, and gives the order's id."""

    def do_make(bom, smv=None, currency="USD", unit_price="4.75") -> int:
        admin = login()

        def add(path, **values):
            reply = web.post(path, json=values, headers=admin)
            assert reply.status_code == 201, reply.text
            return reply.json()["id"]

        units = {name: add("/records/units", name=name) for name in {row[2] for row in bom}}
        items = [
            {
                "material_id": add(
                    "/records/materials", name=name, category=category, unit_id=units[unit]
                ),
                "consumption": use,
                "consumption_basis": basis,
                "shrinkage_percent": more[0] if more else 0,
            }
            for name, category, unit, use, basis, _, _, *more in bom
        ]
        return add(
            "/orders",
            order_no="T-1",
            client_id=add("/records/clients", company_name="Test Buyer", country="Germany"),
            style_id=add("/records/styles", style_no="S-1", description="Trousers", smv=smv, bom_items=items),
            unit_price=unit_price,
            currency=currency,
            delivery_date=str(date.today() + timedelta(days=60)),
            items=[
                {"size": "140", "colour": "Indigo", "pieces": 5000},
                {"size": "146", "colour": "Indigo", "pieces": PIECES - 5000},
            ],
        )

    return do_make


def fill_in(web, user, order_id, bom, other=(), **changes) -> dict:
    """What the merchandiser sends: the BOM lines with prices, and the other costs."""
    start = web.get(f"/orders/{order_id}/costings/start", headers=user).json()
    keep = ("material_id", "description", "quantity")
    lines = [
        {**{name: line[name] for name in keep}, "price": row[5], "price_basis": row[6]}
        for line, row in zip(start["lines"], bom)
    ]
    sheet = {
        "lines": lines + list(other),
        "wash_per_dozen": "4.50",
        "cm_method": "per_dozen",
        "cm_per_dozen": "13.00",
        "additional_percent": "7",
        "exchange_rate_used": "122.70",
    }
    return sheet | changes


def set_status(model, row_id, status):
    with SessionLocal() as db:
        db.get(model, row_id).status = status
        db.commit()


# --- formulas ---


def test_knit_fabric_formula():
    # (70 + 20 + 10) x (50 + 5) x 2 x 180 x 12 / 10,000,000
    kg = knit_kg_per_dozen(D(70), D(20), D(10), D(50), D(5), D(180))
    assert kg == D("2.376")


def test_washed_fabric_formula():
    assert washed_quantity(D(950), D(5)) == 1000
    assert washed_quantity(D(950), D(0)) == 950


def test_cm_from_smv_formula():
    assert cm_per_piece_from_smv(D(12), D("0.05"), D(60)) == D("1.00")


# --- the sheet ---


def test_sheet_matches_the_worked_example(web, add_user, make_order):
    """The same 7,891 trousers as test_costing.py, now from the BOM to the saved sheet."""
    order_id = make_order(BOM)
    user = add_user("merchandiser")
    data = fill_in(web, user, order_id, BOM, OTHER)
    assert D(data["lines"][0]["quantity"]) == D("8680.100")

    preview = web.post(f"/orders/{order_id}/costings/preview", json=data, headers=user)
    assert preview.status_code == 200, preview.text
    assert web.get(f"/orders/{order_id}/costings", headers=user).json() == []  # nothing saved

    saved = web.post(f"/orders/{order_id}/costings", json=data, headers=user)
    assert saved.status_code == 201, saved.text
    sheet = web.get(f"/orders/{order_id}/costings", headers=user).json()[0]
    assert sheet["result"] == preview.json()
    assert (sheet["version"], sheet["status"], sheet["pieces"]) == (1, "draft", PIECES)

    result = sheet["result"]
    expected = {
        "order_value": "37482.25",
        "material_cost": "23999.54",  # 20,398.24 fabric + 3,601.30 trims
        "washing": "2959.13",
        "cm": "8548.58",
        "additional": "2623.76",
        "planned_cost": "38131.00",
        "planned_profit": "-648.75",
        "cost_per_piece": "4.83",
        "profit_per_piece": "-0.08",
    }
    for name, amount in expected.items():
        assert abs(D(result[name]) - D(amount)) <= D("0.01"), name
    assert result["is_loss"] is True


def test_shrinkage_is_added_to_the_booking(web, add_user, make_order):
    bom = [("Denim", "fabric", "yard", "12", "per_dozen", "2", "yard", "5")]
    order_id = make_order(bom)
    start = web.get(f"/orders/{order_id}/costings/start", headers=add_user("merchandiser")).json()
    assert D(start["lines"][0]["quantity"]) == D("8306.316")  # 7,891 / 0.95


def test_material_counted_in_dozens_is_not_divided_twice(web, add_user, make_order):
    bom = [("Button", "trim", "dozen", "0.5", "per_piece", "0.10", "dozen")]  # 6 buttons each
    order_id = make_order(bom)
    user = add_user("merchandiser")
    data = fill_in(web, user, order_id, bom)
    assert D(data["lines"][0]["quantity"]) == PIECES * 6
    result = web.post(f"/orders/{order_id}/costings/preview", json=data, headers=user).json()
    assert D(result["material_cost"]) == D("394.55")  # 3,945.5 dozen x 0.10


def test_cm_from_smv_uses_the_smv_of_the_style(web, add_user, make_order):
    order_id = make_order(BOM[:1], smv="12")
    user = add_user("merchandiser")
    data = fill_in(
        web, user, order_id, BOM[:1],
        cm_method="smv", cm_per_dozen=None, cost_per_minute="0.05", efficiency_percent="60",
    )
    sheet = web.post(f"/orders/{order_id}/costings", json=data, headers=user).json()
    assert D(sheet["smv"]) == 12
    assert D(sheet["result"]["cm"]) == PIECES  # 1.00 for each piece


def test_smv_method_needs_an_smv_on_the_style(web, add_user, make_order):
    order_id = make_order(BOM[:1])
    user = add_user("merchandiser")
    data = fill_in(
        web, user, order_id, BOM[:1], cm_method="smv", cost_per_minute="0.05", efficiency_percent="60"
    )
    reply = web.post(f"/orders/{order_id}/costings/preview", json=data, headers=user)
    assert reply.status_code == 422
    assert "no SMV" in reply.json()["detail"]


@pytest.mark.parametrize(
    "changes",
    [
        {"cm_per_dozen": None},
        {"cm_method": "smv", "cost_per_minute": "0.05"},
        {"cm_method": "smv", "cost_per_minute": "0.05", "efficiency_percent": 0},
        {"exchange_rate_used": 0},
        {"lines": []},
    ],
)
def test_incomplete_sheet_is_refused(web, add_user, make_order, changes):
    order_id = make_order(BOM[:1])
    user = add_user("merchandiser")
    data = fill_in(web, user, order_id, BOM[:1], **changes)
    assert web.post(f"/orders/{order_id}/costings", json=data, headers=user).status_code == 422


def test_fabric_in_yards_cannot_be_priced_per_kg(web, add_user, make_order):
    order_id = make_order(BOM[:1])
    user = add_user("merchandiser")
    data = fill_in(web, user, order_id, BOM[:1])
    data["lines"][0]["price_basis"] = "kg"
    reply = web.post(f"/orders/{order_id}/costings", json=data, headers=user)
    assert reply.status_code == 422
    assert reply.json()["detail"] == "Denim can be priced per yard"


def test_taka_order_always_uses_rate_one(web, add_user, make_order):
    order_id = make_order(BOM[:1], currency="BDT")
    user = add_user("merchandiser")
    data = fill_in(web, user, order_id, BOM[:1])
    sheet = web.post(f"/orders/{order_id}/costings", json=data, headers=user).json()
    assert D(sheet["exchange_rate_used"]) == 1


def test_draft_can_change_and_the_audit_trail_keeps_both(web, add_user, make_order):
    order_id = make_order(BOM[:2])
    user = add_user("merchandiser")
    data = fill_in(web, user, order_id, BOM[:2])
    first = web.post(f"/orders/{order_id}/costings", json=data, headers=user).json()

    data["lines"].pop()
    changed = web.put(f"/costings/{first['id']}", json=data, headers=user)
    assert changed.status_code == 200, changed.text
    assert (changed.json()["version"], len(changed.json()["lines"])) == (1, 1)
    assert D(changed.json()["result"]["planned_cost"]) < D(first["result"]["planned_cost"])

    with SessionLocal() as db:
        logs = db.scalars(
            select(AuditLog).where(AuditLog.table_name == "order_costings").order_by(AuditLog.id)
        ).all()
    assert [log.action for log in logs] == ["create", "update"]
    assert [len(log.new_value["lines"]) for log in logs] == [2, 1]


def test_only_one_sheet_in_progress(web, add_user, make_order):
    order_id = make_order(BOM[:1])
    user = add_user("merchandiser")
    data = fill_in(web, user, order_id, BOM[:1])
    first = web.post(f"/orders/{order_id}/costings", json=data, headers=user).json()
    assert web.post(f"/orders/{order_id}/costings", json=data, headers=user).status_code == 409

    set_status(OrderCosting, first["id"], "approved")
    assert web.put(f"/costings/{first['id']}", json=data, headers=user).status_code == 409
    second = web.post(f"/orders/{order_id}/costings", json=data, headers=user)
    assert (second.status_code, second.json()["version"]) == (201, 2)


def test_costing_is_closed_after_the_order_is_confirmed(web, add_user, make_order):
    order_id = make_order(BOM[:1])
    user = add_user("merchandiser")
    data = fill_in(web, user, order_id, BOM[:1])
    first = web.post(f"/orders/{order_id}/costings", json=data, headers=user).json()
    set_status(Order, order_id, "confirmed")
    assert web.post(f"/orders/{order_id}/costings", json=data, headers=user).status_code == 409
    assert web.put(f"/costings/{first['id']}", json=data, headers=user).status_code == 409


def test_who_can_see_and_who_can_prepare(web, add_user, make_order):
    order_id = make_order(BOM[:1])
    merchandiser = add_user("merchandiser")
    data = fill_in(web, merchandiser, order_id, BOM[:1])
    url = f"/orders/{order_id}/costings"
    for role, see, prepare in [("management", 200, 403), ("store_officer", 403, 403)]:
        user = add_user(role)
        assert web.get(url, headers=user).status_code == see
        assert web.post(url, json=data, headers=user).status_code == prepare
    assert web.get("/orders/999/costings", headers=merchandiser).status_code == 404


def test_knit_fabric_api(web, add_user):
    sizes = {
        "body_length": 70, "sleeve_length": 20, "length_allowance": 10,
        "half_chest": 50, "chest_allowance": 5, "gsm": 180, "pieces": 1200, "shrinkage_percent": 4,
    }
    reply = web.post("/costing/knit-fabric", json=sizes, headers=add_user("merchandiser"))
    assert D(reply.json()["kg_per_dozen"]) == D("2.376")
    assert D(reply.json()["quantity"]) == D("247.500")  # 237.6 / 0.96
