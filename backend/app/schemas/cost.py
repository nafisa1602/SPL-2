"""What the cost API sends back."""

from datetime import date
from decimal import Decimal

from pydantic import BaseModel


class CostEntryOut(BaseModel):
    cost_type: str
    cost_group: str
    cost_date: date
    amount_bdt: Decimal
    source_table: str
    source_id: int
    note: str | None


class OrderCostOut(BaseModel):
    order_no: str
    total_bdt: Decimal
    groups: dict[str, Decimal]
    entries: list[CostEntryOut]
