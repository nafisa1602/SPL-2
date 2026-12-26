"""Create the fictional reference records used by the sample order walkthrough.

Run with ``python -m app.seed_sample_data`` after installing the backend requirements.
This first stage seeds the client, supplier, units, materials, style and BOM. Later
stages can add the order, purchasing, receipt, production and payment records.
"""

from sqlalchemy import select
from sqlalchemy.orm import Session

from app import models  # noqa: F401  (register every table with SQLAlchemy)
from app.database import Base, SessionLocal, engine
from app.models.order import BomItem, Client, Material, Style, Supplier, Unit


CLIENT_NAME = "Demo Buyer 01"
SUPPLIER_NAME = "Demo Supplier 01"
STYLE_NUMBER = "DEMO-TEE-01"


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


def _bom_item(db: Session, style: Style, material: Material, consumption: float) -> None:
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
    """Add the small set of invented records needed before creating a sample order."""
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
            smv=12.5,
        )
        db.add(style)
        db.flush()

    _bom_item(db, style, fabric, 1.65)
    _bom_item(db, style, thread, 0.03)


def main() -> None:
    Base.metadata.create_all(engine)
    with SessionLocal() as db:
        seed_base_records(db)
        db.commit()
    print("Demo base records are ready. No order or transaction records were added yet.")


if __name__ == "__main__":
    main()
