"""1.5 Production and overhead."""

from datetime import date

from sqlalchemy import ForeignKey, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base
from app.models.types import ID, Code, Money, Name, Price


class ProductionLine(Base):
    __tablename__ = "production_lines"

    id: Mapped[ID]
    name: Mapped[Name] = mapped_column(unique=True)


class ProductionEntry(Base):
    """One day's work of one line, on one order, at one stage."""

    __tablename__ = "production_entries"
    __table_args__ = (UniqueConstraint("order_id", "line_id", "stage", "work_date"),)

    id: Mapped[ID]
    order_id: Mapped[int] = mapped_column(ForeignKey("orders.id"))
    line_id: Mapped[int] = mapped_column(ForeignKey("production_lines.id"))
    stage: Mapped[Code]  # cutting, sewing, finishing, packing
    work_date: Mapped[date]
    output_pieces: Mapped[int]
    rejected_pieces: Mapped[int] = mapped_column(default=0)
    reworked_pieces: Mapped[int] = mapped_column(default=0)
    operators: Mapped[int]
    minutes_per_operator: Mapped[int]
    entered_by: Mapped[int] = mapped_column(ForeignKey("users.id"))


class LabourRate(Base):
    __tablename__ = "labour_rates"

    id: Mapped[ID]
    cost_per_minute: Mapped[Price]  # in BDT
    valid_from: Mapped[date] = mapped_column(unique=True)


class OverheadExpense(Base):
    __tablename__ = "overhead_expenses"
    __table_args__ = (UniqueConstraint("month", "expense_type"),)

    id: Mapped[ID]
    month: Mapped[date]  # first day of the month
    expense_type: Mapped[Code]  # electricity, gas, diesel, rent
    amount: Mapped[Money]  # in BDT
