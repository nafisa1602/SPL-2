"""1.3 Costing and quotation."""

from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base
from app.models.types import ID, Code, CreatedAt, Money, Name, Percent, Price, Quantity, Rate


class OrderCosting(Base):
    """A costing sheet. An order can have several versions; the approved one is the standard cost."""

    __tablename__ = "order_costings"
    __table_args__ = (UniqueConstraint("order_id", "version"),)

    id: Mapped[ID]
    order_id: Mapped[int] = mapped_column(ForeignKey("orders.id"))
    version: Mapped[int] = mapped_column(default=1)
    unit_price: Mapped[Price]  # copied, so an old version never changes
    pieces: Mapped[int]
    wash_per_dozen: Mapped[Price]
    cm_per_dozen: Mapped[Price]  # Cut and Make
    additional_percent: Mapped[Percent]
    exchange_rate_used: Mapped[Rate]
    planned_cost: Mapped[Money]
    planned_profit: Mapped[Money]
    status: Mapped[Code] = mapped_column(default="draft")  # draft, submitted, returned, approved
    comment: Mapped[str | None] = mapped_column(String(500))
    created_by: Mapped[int] = mapped_column(ForeignKey("users.id"))
    approved_by: Mapped[int | None] = mapped_column(ForeignKey("users.id"))
    approved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[CreatedAt]

    lines: Mapped[list["CostingLine"]] = relationship()


class CostingLine(Base):
    """One material line on the costing sheet."""

    __tablename__ = "costing_lines"

    id: Mapped[ID]
    costing_id: Mapped[int] = mapped_column(ForeignKey("order_costings.id"))
    material_id: Mapped[int | None] = mapped_column(ForeignKey("materials.id"))
    description: Mapped[Name]
    quantity: Mapped[Quantity]
    price: Mapped[Price]
    price_basis: Mapped[Code]  # yard, kg, piece, dozen
    amount: Mapped[Money]


class Quotation(Base):
    __tablename__ = "quotations"

    id: Mapped[ID]
    quotation_no: Mapped[Code] = mapped_column(unique=True)
    costing_id: Mapped[int] = mapped_column(ForeignKey("order_costings.id"), unique=True)
    status: Mapped[Code] = mapped_column(default="sent")  # sent, accepted, rejected
    sent_at: Mapped[CreatedAt]
    answered_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
