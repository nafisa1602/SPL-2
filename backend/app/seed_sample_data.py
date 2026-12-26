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
from app.models.cost import CostType
from app.models.costing import CostingLine, OrderCosting
from app.models.export import Payment, Shipment, ShipmentItem
from app.models.production import LabourRate, ProductionEntry, ProductionLine
from app.models.purchase import (
    GoodsReceipt,
    GoodsReceiptItem,
    PurchaseOrder,
    PurchaseOrderItem,
    StockMovement,
)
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
from app.services.ledger import save_cost

CLIENT_NAME = "Sample Buyer - Blue Harbor Retail"
SUPPLIER_NAME = "Sample Supplier - Riverloom Textiles"
STYLE_NUMBER = "BH-TEE-2701"
ORDER_NUMBER = "BH-2027-001"
FABRIC_NAME = "Sample Cotton Single Jersey"
THREAD_NAME = "Sample Polyester Sewing Thread"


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


def _bom_item(
    db: Session,
    style: Style,
    material: Material,
    consumption: Decimal,
    shrinkage_percent: Decimal = Decimal("0.000"),
) -> None:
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
                shrinkage_percent=shrinkage_percent,
            )
        )
    else:
        item.consumption = consumption
        item.consumption_basis = "per_piece"
        item.shrinkage_percent = shrinkage_percent


def seed_base_records(db: Session) -> None:
    """Add the invented client, supplier and style records used by the demo order."""
    client = db.scalar(select(Client).where(Client.company_name == CLIENT_NAME))
    if client is None:
        db.add(
            Client(
                company_name=CLIENT_NAME,
                country="Bangladesh",
                contact_person="Mara Sample",
                email="merchandising@blue-harbor.example",
            )
        )

    supplier = db.scalar(select(Supplier).where(Supplier.name == SUPPLIER_NAME))
    if supplier is None:
        db.add(Supplier(name=SUPPLIER_NAME, country="Bangladesh"))

    yard = _unit(db, "yard")
    kilogram = _unit(db, "kg")
    _unit(db, "piece")

    fabric = _material(db, FABRIC_NAME, "fabric", yard)
    thread = _material(db, THREAD_NAME, "trim", kilogram)

    style = db.scalar(select(Style).where(Style.style_no == STYLE_NUMBER))
    if style is None:
        style = Style(
            style_no=STYLE_NUMBER,
            description="180 GSM short-sleeve crew-neck cotton T-shirt",
            smv=Decimal("12.5"),
            hs_code="610910",
        )
        db.add(style)
        db.flush()
    else:
        style.description = "180 GSM short-sleeve crew-neck cotton T-shirt"
        style.smv = Decimal("12.5")
        style.hs_code = "610910"

    _bom_item(db, style, fabric, Decimal("1.65"), Decimal("5.000"))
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

    fabric_quantity = Decimal("1.65") * pieces * Decimal("1.05")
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

    fabric = _material(db, FABRIC_NAME, "fabric", yard)
    thread = _material(db, THREAD_NAME, "trim", kilogram)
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



PO_NUMBER = "BH-PO-2027-001"
RECEIPT_NUMBER = "BH-GR-2027-001"
INVOICE_NUMBER = "BH-INV-2027-001"
PRODUCTION_LINE_NAME = "Sample Sewing Line 1"


def _get_or_create_purchase_item(
    db: Session,
    purchase_order: PurchaseOrder,
    material: Material,
    quantity: Decimal,
    price: Decimal,
    colour: str | None,
) -> PurchaseOrderItem:
    item = db.scalar(
        select(PurchaseOrderItem).where(
            PurchaseOrderItem.purchase_order_id == purchase_order.id,
            PurchaseOrderItem.material_id == material.id,
        )
    )
    if item is None:
        item = PurchaseOrderItem(
            purchase_order_id=purchase_order.id,
            material_id=material.id,
            colour=colour,
            quantity=quantity,
            price=price,
        )
        db.add(item)
        db.flush()
    return item


def _seed_purchase_and_receipt(
    db: Session, order: Order, admin: User, fabric: Material, thread: Material
) -> tuple[PurchaseOrder, list[PurchaseOrderItem], GoodsReceipt, list[GoodsReceiptItem]]:
    supplier = db.scalar(select(Supplier).where(Supplier.name == SUPPLIER_NAME))
    if supplier is None:
        raise RuntimeError("Demo supplier is missing; run the sample data script again.")

    purchase_order = db.scalar(select(PurchaseOrder).where(PurchaseOrder.po_no == PO_NUMBER))
    if purchase_order is None:
        purchase_order = PurchaseOrder(
            po_no=PO_NUMBER,
            supplier_id=supplier.id,
            order_id=order.id,
            order_date=date(2027, 1, 2),
            currency="BDT",
            exchange_rate_used=Decimal("1.000000"),
            freight=Decimal("4000.00"),
            is_bonded=False,
        )
        db.add(purchase_order)
        db.flush()

    po_fabric = _get_or_create_purchase_item(
        db, purchase_order, fabric, Decimal("2079.000"), Decimal("80.0000"), "Navy"
    )
    po_thread = _get_or_create_purchase_item(
        db, purchase_order, thread, Decimal("37.800"), Decimal("1200.0000"), None
    )

    receipt = db.scalar(select(GoodsReceipt).where(GoodsReceipt.receipt_no == RECEIPT_NUMBER))
    if receipt is None:
        receipt = GoodsReceipt(
            receipt_no=RECEIPT_NUMBER,
            purchase_order_id=purchase_order.id,
            received_date=date(2027, 1, 20),
            received_by=admin.id,
        )
        db.add(receipt)
        db.flush()

    receipt_items = []
    for po_item in (po_fabric, po_thread):
        receipt_item = db.scalar(
            select(GoodsReceiptItem).where(
                GoodsReceiptItem.goods_receipt_id == receipt.id,
                GoodsReceiptItem.purchase_order_item_id == po_item.id,
            )
        )
        if receipt_item is None:
            receipt_item = GoodsReceiptItem(
                goods_receipt_id=receipt.id,
                purchase_order_item_id=po_item.id,
                quantity=po_item.quantity,
            )
            db.add(receipt_item)
            db.flush()
        receipt_items.append(receipt_item)

    return purchase_order, [po_fabric, po_thread], receipt, receipt_items


def _seed_stock_movement(
    db: Session,
    order: Order,
    admin: User,
    material: Material,
    movement_type: str,
    quantity: Decimal,
    unit_cost: Decimal,
) -> None:
    movement = db.scalar(
        select(StockMovement).where(
            StockMovement.order_id == order.id,
            StockMovement.material_id == material.id,
            StockMovement.movement_type == movement_type,
            StockMovement.quantity == quantity,
        )
    )
    if movement is None:
        db.add(
            StockMovement(
                material_id=material.id,
                order_id=order.id,
                movement_type=movement_type,
                quantity=quantity,
                unit_cost=unit_cost,
                created_by=admin.id,
            )
        )


def _seed_production(db: Session, order: Order, admin: User, pieces: int) -> list[ProductionEntry]:
    line = db.scalar(select(ProductionLine).where(ProductionLine.name == PRODUCTION_LINE_NAME))
    if line is None:
        line = ProductionLine(name=PRODUCTION_LINE_NAME)
        db.add(line)
        db.flush()

    stages = [
        ("cutting", date(2027, 2, 1)),
        ("sewing", date(2027, 2, 5)),
        ("finishing", date(2027, 2, 9)),
        ("packing", date(2027, 2, 10)),
    ]
    entries = []
    for stage, work_date in stages:
        entry = db.scalar(
            select(ProductionEntry).where(
                ProductionEntry.order_id == order.id,
                ProductionEntry.line_id == line.id,
                ProductionEntry.stage == stage,
                ProductionEntry.work_date == work_date,
            )
        )
        if entry is None:
            entry = ProductionEntry(
                order_id=order.id,
                line_id=line.id,
                stage=stage,
                work_date=work_date,
                output_pieces=pieces,
                rejected_pieces=0,
                reworked_pieces=0,
                operators=15,
                minutes_per_operator=480,
                entered_by=admin.id,
            )
            db.add(entry)
            db.flush()
        entries.append(entry)

    rate_date = date(2027, 1, 1)
    rate = db.scalar(select(LabourRate).where(LabourRate.valid_from == rate_date))
    if rate is None:
        db.add(LabourRate(cost_per_minute=Decimal("0.5000"), valid_from=rate_date))
    return entries


def _cost_type(db: Session, name: str, cost_group: str) -> CostType:
    cost_type = db.scalar(select(CostType).where(CostType.name == name))
    if cost_type is None:
        cost_type = CostType(name=name, cost_group=cost_group)
        db.add(cost_type)
        db.flush()
    return cost_type


def _seed_actual_cost(
    db: Session,
    order: Order,
    cost_type: str,
    cost_date: date,
    amount: Decimal,
    source,
    note: str,
) -> None:
    save_cost(
        db,
        order_id=order.id,
        cost_type=cost_type,
        amount_bdt=amount,
        cost_date=cost_date,
        source=source,
        note=note,
    )


def _seed_shipment_and_payment(
    db: Session, order: Order, admin: User, order_items: list[OrderItem]
) -> Shipment:
    shipment = db.scalar(select(Shipment).where(Shipment.invoice_no == INVOICE_NUMBER))
    if shipment is None:
        shipment = Shipment(
            invoice_no=INVOICE_NUMBER,
            order_id=order.id,
            invoice_date=date(2027, 2, 12),
            transport_mode="sea",
            bill_of_lading_date=date(2027, 2, 12),
            credit_days=30,
            cartons=60,
            net_weight_kg=Decimal("280.000"),
            gross_weight_kg=Decimal("320.000"),
            volume_cbm=Decimal("4.500"),
            hs_code="610910",
        )
        db.add(shipment)
        db.flush()

    for order_item in order_items:
        shipment_item = db.scalar(
            select(ShipmentItem).where(
                ShipmentItem.shipment_id == shipment.id,
                ShipmentItem.order_item_id == order_item.id,
            )
        )
        if shipment_item is None:
            db.add(
                ShipmentItem(
                    shipment_id=shipment.id,
                    order_item_id=order_item.id,
                    pieces=order_item.pieces,
                )
            )

    payment_date = date(2027, 3, 14)
    payment = db.scalar(
        select(Payment).where(
            Payment.shipment_id == shipment.id,
            Payment.received_date == payment_date,
        )
    )
    if payment is None:
        amount = order.unit_price * sum(item.pieces for item in order_items)
        db.add(
            Payment(
                shipment_id=shipment.id,
                received_date=payment_date,
                amount=amount,
                currency=order.currency,
                exchange_rate_used=Decimal("1.000000"),
                amount_bdt=amount,
                entered_by=admin.id,
            )
        )
    return shipment


def _seed_status_history(db: Session, order: Order, admin: User) -> None:
    transitions = [
        ("confirmed", "material_sourcing"),
        ("material_sourcing", "in_production"),
        ("in_production", "quality_check"),
        ("quality_check", "shipped"),
        ("shipped", "paid"),
        ("paid", "closed"),
    ]
    for old_status, new_status in transitions:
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
    order.status = "closed"


def seed_transaction_records(db: Session) -> None:
    """Complete the demo order from material purchase through buyer payment."""
    order = db.scalar(select(Order).where(Order.order_no == ORDER_NUMBER))
    admin = _admin_user(db)
    if order is None:
        raise RuntimeError("Demo order is missing; run the sample data script again.")

    fabric = db.scalar(select(Material).where(Material.name == FABRIC_NAME))
    thread = db.scalar(select(Material).where(Material.name == THREAD_NAME))
    if fabric is None or thread is None:
        raise RuntimeError("Demo materials are missing; run the sample data script again.")

    # The demo script is safe to rerun: temporarily move a closed demo order
    # back to paid so save_cost() can refresh its source-linked sample costs.
    if order.status == "closed":
        order.status = "paid"
        db.flush()

    purchase_order, po_items, _, _ = _seed_purchase_and_receipt(db, order, admin, fabric, thread)
    _seed_stock_movement(db, order, admin, fabric, "received", Decimal("2079.000"), Decimal("80.0000"))
    _seed_stock_movement(db, order, admin, thread, "received", Decimal("37.800"), Decimal("1200.0000"))
    _seed_stock_movement(db, order, admin, fabric, "issued", Decimal("-1980.000"), Decimal("80.0000"))
    _seed_stock_movement(db, order, admin, thread, "issued", Decimal("-36.000"), Decimal("1200.0000"))

    pieces = sum(item.pieces for item in db.scalars(select(OrderItem).where(OrderItem.order_id == order.id)))
    production_entries = _seed_production(db, order, admin, pieces)

    _cost_type(db, "fabric", "material")
    _cost_type(db, "trim", "material")
    _cost_type(db, "freight", "commercial")
    _cost_type(db, "labour", "making")
    _seed_actual_cost(
        db, order, "fabric", date(2027, 1, 20), po_items[0].quantity * po_items[0].price,
        po_items[0], "Demo fabric received for the order",
    )
    _seed_actual_cost(
        db, order, "trim", date(2027, 1, 20), po_items[1].quantity * po_items[1].price,
        po_items[1], "Demo thread received for the order",
    )
    _seed_actual_cost(
        db, order, "freight", date(2027, 1, 20), purchase_order.freight,
        purchase_order, "Freight on the demo purchase order",
    )
    labour_rate = db.scalar(select(LabourRate).where(LabourRate.valid_from == date(2027, 1, 1)))
    if labour_rate is None:
        raise RuntimeError("Demo labour rate is missing.")
    for entry in production_entries:
        labour_amount = Decimal(entry.operators * entry.minutes_per_operator) * labour_rate.cost_per_minute
        _seed_actual_cost(
            db, order, "labour", entry.work_date, labour_amount,
            entry, f"Demo {entry.stage} labour",
        )

    order_items = list(db.scalars(select(OrderItem).where(OrderItem.order_id == order.id)))
    _seed_shipment_and_payment(db, order, admin, order_items)
    _seed_status_history(db, order, admin)

def main() -> None:
    Base.metadata.create_all(engine)
    with SessionLocal() as db:
        seed_base_records(db)
        db.flush()
        seed_order_records(db)
        seed_transaction_records(db)
        db.commit()
    print("The demo order, from material purchase through buyer payment, is ready.")


if __name__ == "__main__":
    main()
