"""1.4 Purchase and inventory."""

from datetime import date

from sqlalchemy import CheckConstraint, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base
from app.models.types import ID, Code, CreatedAt, Currency, Money, Percent, Price, Quantity, Rate


class SalesContract(Base):
    """The agreement with a client. Supplier letters of credit are opened against it."""

    __tablename__ = "sales_contracts"

    id: Mapped[ID]
    contract_no: Mapped[Code] = mapped_column(unique=True)
    client_id: Mapped[int] = mapped_column(ForeignKey("clients.id"))
    contract_date: Mapped[date]
    value: Mapped[Money]
    currency: Mapped[Currency]
    credit_days: Mapped[int] = mapped_column(default=0)  # 0 = the client pays at sight


class LetterOfCredit(Base):
    __tablename__ = "letters_of_credit"

    id: Mapped[ID]
    lc_no: Mapped[Code] = mapped_column(unique=True)
    supplier_id: Mapped[int] = mapped_column(ForeignKey("suppliers.id"))
    sales_contract_id: Mapped[int | None] = mapped_column(ForeignKey("sales_contracts.id"))
    issue_date: Mapped[date]
    value: Mapped[Money]
    currency: Mapped[Currency]
    credit_days: Mapped[int] = mapped_column(default=0)  # 0 = paid at sight
    interest_percent: Mapped[Percent] = mapped_column(default=0)  # yearly, for paying later
    payment_due_date: Mapped[date | None]


class PurchaseOrder(Base):
    __tablename__ = "purchase_orders"

    id: Mapped[ID]
    po_no: Mapped[Code] = mapped_column(unique=True)
    supplier_id: Mapped[int] = mapped_column(ForeignKey("suppliers.id"))
    order_id: Mapped[int | None] = mapped_column(ForeignKey("orders.id"))  # empty = general stock
    lc_id: Mapped[int | None] = mapped_column(ForeignKey("letters_of_credit.id"))
    order_date: Mapped[date]
    currency: Mapped[Currency]
    exchange_rate_used: Mapped[Rate]
    freight: Mapped[Money] = mapped_column(default=0)
    is_bonded: Mapped[bool] = mapped_column(default=True)  # bonded = no import duty

    items: Mapped[list["PurchaseOrderItem"]] = relationship()


class PurchaseOrderItem(Base):
    __tablename__ = "purchase_order_items"

    id: Mapped[ID]
    purchase_order_id: Mapped[int] = mapped_column(ForeignKey("purchase_orders.id"))
    material_id: Mapped[int] = mapped_column(ForeignKey("materials.id"))
    colour: Mapped[Code | None]
    quantity: Mapped[Quantity]
    price: Mapped[Price]


class GoodsReceipt(Base):
    __tablename__ = "goods_receipts"

    id: Mapped[ID]
    receipt_no: Mapped[Code] = mapped_column(unique=True)
    purchase_order_id: Mapped[int] = mapped_column(ForeignKey("purchase_orders.id"))
    received_date: Mapped[date]
    received_by: Mapped[int] = mapped_column(ForeignKey("users.id"))

    items: Mapped[list["GoodsReceiptItem"]] = relationship()


class GoodsReceiptItem(Base):
    __tablename__ = "goods_receipt_items"

    id: Mapped[ID]
    goods_receipt_id: Mapped[int] = mapped_column(ForeignKey("goods_receipts.id"))
    purchase_order_item_id: Mapped[int] = mapped_column(ForeignKey("purchase_order_items.id"))
    quantity: Mapped[Quantity]


class StockMovement(Base):
    """Every change in stock. Current stock = SUM(quantity), so rows are never edited."""

    __tablename__ = "stock_movements"
    __table_args__ = (CheckConstraint("quantity <> 0", name="stock_movements_not_zero"),)

    id: Mapped[ID]
    material_id: Mapped[int] = mapped_column(ForeignKey("materials.id"))
    order_id: Mapped[int | None] = mapped_column(ForeignKey("orders.id"))
    movement_type: Mapped[Code]  # received, issued, returned, wasted, adjusted
    quantity: Mapped[Quantity]  # plus = into the store, minus = out of the store
    unit_cost: Mapped[Price]  # in BDT
    created_by: Mapped[int] = mapped_column(ForeignKey("users.id"))
    created_at: Mapped[CreatedAt]
