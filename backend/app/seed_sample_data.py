"""Seed the fictional records used by the sample order walkthrough.

Run ``python -m app.setup_db`` first, then ``python -m app.seed_sample_data``.
This stage adds reference records and an approved order costing. Later stages
can add purchasing, receipt, production, shipment and payment records.
"""

from datetime import date, datetime, timezone
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session

from app import models  # noqa: F401  (register every table with SQLAlchemy)
from app.database import Base, SessionLocal, engine
from app.models.costing import CostingLine, OrderCosting
from app.models.order import (
    BomItem,
    Client,
    Material,
    Order,
    OrderItem,
    OrderStatusHistory,
    Style,
    Supplier,
    Unit,
)
from app.models.user import Role, User
from app.services.costing import planned_result

CLIENT_NAME = "Demo Buyer 01"
SUPPLIER_NAME = "Demo Supplier 01"
STYLE_NUMBER = "DEMO-TEE-01"
ORDER_NUMBER = "DEMO-ORDER-01"


def _unit(db: Session, name: str) -> Unit:
    unit = db.scalar(select(Unit).where(Unit.name == name))
    if unit is None:
        unit = Unit(name=name)
        db.add(unit)
        db.flush()
    return unit


def _material(db: Session, name: str, category: str, unit: Unit) -> Material:
    material = db.scalar(
        select(Material).where(
            Material.name == name,
            Material.category == category,
            Material.unit_id == unit.id,
        )
    )
    if material is None:
        material = Material(name=name, category=category, unit_id=unit.id)
        db.add(material)
        db.flush()
    return material


def _bom_item(db: Session, style: Style, material: Material, consumption: Decimal) -> None:
    item = db.scalar(
        select(BomItem).where(
            BomItem.style_id == style.id,
            BomItem.material_id == material.id,
        )
    )
    if item is None:
        db.add(
            BomItem(
                style_id=style.id,
                material_id=material.id,
                consumption=consumption,
                consumption_basis="per_piece",
            )
        )


def seed_base_records(db: Session) -> None:
    """Add the invented client, supplier and style records used by the demo order."""
    client = db.scalar(select(Client).where(Client.company_name == CLIENT_NAME))
    if client is None:
        db.add(
            Client(
                company_name=CLIENT_NAME,
                country="Bangladesh",
                contact_person="Riley Demo",
                email="buyer01@example.invalid",
            )
        )

    supplier = db.scalar(select(Supplier).where(Supplier.name == SUPPLIER_NAME))
    if supplier is None:
        db.add(Supplier(name=SUPPLIER_NAME, country="Bangladesh"))

    yard = _unit(db, "yard")
    kilogram = _unit(db, "kg")
    _unit(db, "piece")

    fabric = _material(db, "Demo Cotton Jersey", "fabric", yard)
    thread = _material(db, "Demo Sewing Thread", "trim", kilogram)

    style = db.scalar(select(Style).where(Style.style_no == STYLE_NUMBER))
    if style is None:
        style = Style(
            style_no=STYLE_NUMBER,
            description="Demo short-sleeve crew-neck T-shirt",
            smv=Decimal("12.5"),
        )
        db.add(style)
        db.flush()

    _bom_item(db, style, fabric, Decimal("1.65"))
    _bom_item(db, style, thread, Decimal("0.03"))


def _admin_user(db: Session) -> User:
    user = db.scalar(
        select(User)
        .join(User.role)
        .where(Role.name == "administrator", User.is_active.is_(True))
        .order_by(User.id)
    )
    if user is None:
        raise RuntimeError("Create the first administrator with `python -m app.setup_db` before seeding the sample order.")
    return user


def _seed_order_items(db: Session, order: Order) -> int:
    """Add size/colour quantities and return their total piece count."""
    quantities = [
        ("S", "Navy", 100),
        ("M", "Navy", 200),
        ("L", "Navy", 200),
        ("XL", "Navy", 100),
        ("S", "Charcoal", 100),
        ("M", "Charcoal", 200),
        ("L", "Charcoal", 200),
        ("XL", "Charcoal", 100),
    ]
    total = 0
    for size, colour, pieces in quantities:
        item = db.scalar(
            select(OrderItem).where(
                OrderItem.order_id == order.id,
                OrderItem.size == size,
                OrderItem.colour == colour,
            )
        )
        if item is None:
            db.add(OrderItem(order_id=order.id, size=size, colour=colour, pieces=pieces))
        total += pieces
    return total


def _seed_costing(db: Session, order: Order, admin: User, pieces: int, fabric: Material, thread: Material) -> None:
    costing = db.scalar(
        select(OrderCosting).where(OrderCosting.order_id == order.id, OrderCosting.version == 1)
    )
    if costing is not None:
        return

    fabric_quantity = Decimal("1.65") * pieces
    thread_quantity = Decimal("0.03") * pieces
    fabric_price = Decimal("80.00")
    thread_price = Decimal("1200.00")
    material_cost = fabric_quantity * fabric_price + thread_quantity * thread_price
    wash_per_dozen = Decimal("45.00")
    cm_per_dozen = Decimal("150.00")
    additional_percent = Decimal("5.000")
    result = planned_result(
        pieces=pieces,
        unit_price=order.unit_price,
        material_cost=material_cost,
        wash_per_dozen=wash_per_dozen,
        cm_per_dozen=cm_per_dozen,
        additional_percent=additional_percent,
    )

    costing = OrderCosting(
        order_id=order.id,
        version=1,
        unit_price=order.unit_price,
        pieces=pieces,
        wash_per_dozen=wash_per_dozen,
        cm_per_dozen=cm_per_dozen,
        additional_percent=additional_percent,
        exchange_rate_used=Decimal("1.000000"),
        planned_cost=result["planned_cost"],
        planned_profit=result["planned_profit"],
        status="approved",
        comment="Invented sample costing; prices are in BDT.",
        created_by=admin.id,
        approved_by=admin.id,
        approved_at=datetime.now(timezone.utc),
    )
    db.add(costing)
    db.flush()
    db.add_all(
        [
            CostingLine(
                costing_id=costing.id,
                material_id=fabric.id,
                description=fabric.name,
                quantity=fabric_quantity,
                price=fabric_price,
                price_basis="yard",
                amount=fabric_quantity * fabric_price,
            ),
            CostingLine(
                costing_id=costing.id,
                material_id=thread.id,
                description=thread.name,
                quantity=thread_quantity,
                price=thread_price,
                price_basis="kg",
                amount=thread_quantity * thread_price,
            ),
        ]
    )


def seed_order_records(db: Session) -> None:
    """Create one confirmed demo order and its approved costing sheet."""
    admin = _admin_user(db)
    client = db.scalar(select(Client).where(Client.company_name == CLIENT_NAME))
    style = db.scalar(select(Style).where(Style.style_no == STYLE_NUMBER))
    yard = db.scalar(select(Unit).where(Unit.name == "yard"))
    kilogram = db.scalar(select(Unit).where(Unit.name == "kg"))
    if client is None or style is None or yard is None or kilogram is None:
        raise RuntimeError("Demo reference records are missing; run the sample data script again.")

    fabric = _material(db, "Demo Cotton Jersey", "fabric", yard)
    thread = _material(db, "Demo Sewing Thread", "trim", kilogram)
    order = db.scalar(select(Order).where(Order.order_no == ORDER_NUMBER))
    if order is None:
        order = Order(
            order_no=ORDER_NUMBER,
            client_id=client.id,
            style_id=style.id,
            unit_price=Decimal("450.00"),
            currency="BDT",
            delivery_date=date(2027, 2, 15),
            status="confirmed",
            created_by=admin.id,
        )
        db.add(order)
        db.flush()

    pieces = _seed_order_items(db, order)
    for old_status, new_status in [(None, "inquiry"), ("inquiry", "costed"), ("costed", "confirmed")]:
        existing = db.scalar(
            select(OrderStatusHistory).where(
                OrderStatusHistory.order_id == order.id,
                OrderStatusHistory.old_status == old_status,
                OrderStatusHistory.new_status == new_status,
            )
        )
        if existing is None:
            db.add(
                OrderStatusHistory(
                    order_id=order.id,
                    old_status=old_status,
                    new_status=new_status,
                    changed_by=admin.id,
                )
            )
    _seed_costing(db, order, admin, pieces, fabric, thread)


def main() -> None:
    Base.metadata.create_all(engine)
    with SessionLocal() as db:
        seed_base_records(db)
        db.flush()
        seed_order_records(db)
        db.commit()
    print("Demo reference records, confirmed order and approved costing are ready.")
    print("Purchase and later transaction records are not seeded yet.")


if __name__ == "__main__":
    main()
