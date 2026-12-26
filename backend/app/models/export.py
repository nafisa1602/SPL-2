"""1.6 Export and payment."""

from datetime import date

from sqlalchemy import ForeignKey, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base
from app.models.types import ID, Code, Currency, Money, Name, Percent, Quantity, Rate


class Shipment(Base):
    __tablename__ = "shipments"

    id: Mapped[ID]
    invoice_no: Mapped[Code] = mapped_column(unique=True)
    order_id: Mapped[int] = mapped_column(ForeignKey("orders.id"))
    invoice_date: Mapped[date]
    transport_mode: Mapped[Code]  # sea, air, road
    bill_of_lading_date: Mapped[date | None]
    credit_days: Mapped[int] = mapped_column(default=0)
    cartons: Mapped[int]
    net_weight_kg: Mapped[Quantity]
    gross_weight_kg: Mapped[Quantity]
    volume_cbm: Mapped[Quantity]
    hs_code: Mapped[str | None] = mapped_column(String(12))

    items: Mapped[list["ShipmentItem"]] = relationship()


class ShipmentItem(Base):
    """Pieces shipped for one ordered size and colour, so a shortage is visible."""

    __tablename__ = "shipment_items"
    __table_args__ = (UniqueConstraint("shipment_id", "order_item_id"),)

    id: Mapped[ID]
    shipment_id: Mapped[int] = mapped_column(ForeignKey("shipments.id"))
    order_item_id: Mapped[int] = mapped_column(ForeignKey("order_items.id"))
    pieces: Mapped[int]


class Payment(Base):
    __tablename__ = "payments"

    id: Mapped[ID]
    shipment_id: Mapped[int] = mapped_column(ForeignKey("shipments.id"))
    received_date: Mapped[date]
    amount: Mapped[Money]
    currency: Mapped[Currency]
    exchange_rate_used: Mapped[Rate]
    amount_bdt: Mapped[Money]
    interest_bdt: Mapped[Money] = mapped_column(default=0)  # kept by the bank for paying early
    entered_by: Mapped[int] = mapped_column(ForeignKey("users.id"))


class TaxRule(Base):
    """A tax, duty or incentive that is valid between two dates."""

    __tablename__ = "tax_rules"

    id: Mapped[ID]
    name: Mapped[Name]
    rule_type: Mapped[Code]  # source_tax, import_duty, cash_incentive
    percent: Mapped[Percent]
    valid_from: Mapped[date]
    valid_to: Mapped[date | None]
