"""1.2 Order management, with the basic records it needs."""

from datetime import date

from sqlalchemy import CheckConstraint, ForeignKey, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base
from app.models.types import ID, Code, CreatedAt, Currency, Name, Percent, Price, Quantity

ORDER_STATUSES = [
    "inquiry",
    "costed",
    "confirmed",
    "material_sourcing",
    "in_production",
    "quality_check",
    "shipped",
    "paid",
    "closed",
    "cancelled",
]


class Client(Base):
    __tablename__ = "clients"

    id: Mapped[ID]
    company_name: Mapped[Name] = mapped_column(unique=True)
    country: Mapped[Name]
    contact_person: Mapped[Name | None]
    email: Mapped[str | None] = mapped_column(String(254))


class Supplier(Base):
    __tablename__ = "suppliers"

    id: Mapped[ID]
    name: Mapped[Name] = mapped_column(unique=True)
    country: Mapped[Name]


class Unit(Base):
    __tablename__ = "units"

    id: Mapped[ID]
    name: Mapped[Code] = mapped_column(unique=True)  # yard, kg, piece, dozen


class Material(Base):
    __tablename__ = "materials"

    id: Mapped[ID]
    name: Mapped[Name]
    category: Mapped[Code]  # fabric, trim, packing
    unit_id: Mapped[int] = mapped_column(ForeignKey("units.id"))
    hs_code: Mapped[str | None] = mapped_column(String(12))

    unit: Mapped[Unit] = relationship()


class Style(Base):
    __tablename__ = "styles"

    id: Mapped[ID]
    style_no: Mapped[Code] = mapped_column(unique=True)
    description: Mapped[str] = mapped_column(String(255))
    smv: Mapped[Quantity | None]  # Standard Minute Value: minutes to sew one piece
    hs_code: Mapped[str | None] = mapped_column(String(12))

    bom_items: Mapped[list["BomItem"]] = relationship(cascade="all, delete-orphan")


class BomItem(Base):
    """One material in the Bill of Materials of a style."""

    __tablename__ = "bom_items"
    __table_args__ = (
        UniqueConstraint("style_id", "material_id"),
        CheckConstraint(
            "shrinkage_percent >= 0 AND shrinkage_percent < 100", name="bom_items_shrinkage_range"
        ),
    )

    id: Mapped[ID]
    style_id: Mapped[int] = mapped_column(ForeignKey("styles.id"))
    material_id: Mapped[int] = mapped_column(ForeignKey("materials.id"))
    consumption: Mapped[Quantity]
    consumption_basis: Mapped[Code]  # per_dozen or per_piece
    shrinkage_percent: Mapped[Percent] = mapped_column(default=0)  # fabric lost in washing

    material: Mapped[Material] = relationship()


class Order(Base):
    __tablename__ = "orders"

    id: Mapped[ID]
    order_no: Mapped[Code] = mapped_column(unique=True)
    client_id: Mapped[int] = mapped_column(ForeignKey("clients.id"))
    style_id: Mapped[int] = mapped_column(ForeignKey("styles.id"))
    sales_contract_id: Mapped[int | None] = mapped_column(ForeignKey("sales_contracts.id"))
    unit_price: Mapped[Price]
    currency: Mapped[Currency]
    delivery_date: Mapped[date]
    status: Mapped[Code] = mapped_column(default="inquiry")
    created_by: Mapped[int] = mapped_column(ForeignKey("users.id"))
    created_at: Mapped[CreatedAt]

    client: Mapped[Client] = relationship()
    style: Mapped[Style] = relationship()
    items: Mapped[list["OrderItem"]] = relationship()


class OrderItem(Base):
    """Pieces ordered in one size and colour."""

    __tablename__ = "order_items"
    __table_args__ = (
        UniqueConstraint("order_id", "size", "colour"),
        CheckConstraint("pieces > 0", name="order_items_pieces_positive"),
    )

    id: Mapped[ID]
    order_id: Mapped[int] = mapped_column(ForeignKey("orders.id"))
    size: Mapped[Code]
    colour: Mapped[Code]
    pieces: Mapped[int]


class OrderStatusHistory(Base):
    __tablename__ = "order_status_history"

    id: Mapped[ID]
    order_id: Mapped[int] = mapped_column(ForeignKey("orders.id"))
    old_status: Mapped[Code | None]
    new_status: Mapped[Code]
    changed_by: Mapped[int] = mapped_column(ForeignKey("users.id"))
    changed_at: Mapped[CreatedAt]
