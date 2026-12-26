"""1.8 Cost tracking and reports."""

from datetime import date

from sqlalchemy import ForeignKey, Index, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base
from app.models.types import ID, Code, CreatedAt, Money


class CostType(Base):
    __tablename__ = "cost_types"

    id: Mapped[ID]
    name: Mapped[Code] = mapped_column(unique=True)  # fabric, labour, freight
    cost_group: Mapped[Code]  # material, making, overhead, commercial, incident, currency


class OrderCostEntry(Base):
    """Every actual cost of every order is saved here.

    Actual cost of an order = SUM(amount_bdt).
    source_table and source_id say which record caused the cost.
    """

    __tablename__ = "order_cost_entries"
    __table_args__ = (
        Index("ix_cost_entries_source", "source_table", "source_id"),
        # One source can add each cost type only once to an order, so nothing is counted twice.
        UniqueConstraint(
            "order_id", "cost_type_id", "source_table", "source_id", name="uq_cost_entries_once"
        ),
    )

    id: Mapped[ID]
    order_id: Mapped[int] = mapped_column(ForeignKey("orders.id"), index=True)
    cost_type_id: Mapped[int] = mapped_column(ForeignKey("cost_types.id"))
    cost_date: Mapped[date]
    amount_bdt: Mapped[Money]
    source_table: Mapped[Code]
    source_id: Mapped[int]
    note: Mapped[str | None] = mapped_column(String(255))
    created_at: Mapped[CreatedAt]
