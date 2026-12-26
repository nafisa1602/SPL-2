"""The invented sample tells one consistent purchase-to-payment story."""

from decimal import Decimal

from sqlalchemy import func, select

from app.database import SessionLocal
from app.models.cost import OrderCostEntry
from app.models.export import Payment
from app.models.order import BomItem, Order, OrderItem
from app.seed_sample_data import ORDER_NUMBER, main as seed_demo


def test_sample_order_is_complete_and_reseeding_uses_the_ledger_idempotently(web):
    seed_demo()
    seed_demo()

    with SessionLocal() as db:
        order = db.scalar(select(Order).where(Order.order_no == ORDER_NUMBER))
        assert order is not None
        assert order.status == "closed"
        assert order.client.company_name == "Sample Buyer - Blue Harbor Retail"
        assert sum(item.pieces for item in db.scalars(select(OrderItem).where(OrderItem.order_id == order.id))) == 1200
        assert db.scalar(select(func.count(Payment.id))) == 1
        assert db.scalar(select(func.count(OrderCostEntry.id))) == 7
        fabric_bom = db.scalar(select(BomItem).where(BomItem.style_id == order.style_id, BomItem.consumption == Decimal("1.65")))
        assert fabric_bom is not None
        assert fabric_bom.shrinkage_percent == Decimal("5.000")
