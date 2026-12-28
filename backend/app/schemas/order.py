"""Input and output shapes for basic order entry."""

from datetime import date, datetime
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, Field, field_validator


class OrderItemCreate(BaseModel):
    size: str = Field(min_length=1, max_length=50)
    colour: str = Field(min_length=1, max_length=50)
    pieces: int = Field(gt=0)


class OrderCreate(BaseModel):
    order_no: str = Field(min_length=1, max_length=50)
    client_id: int = Field(gt=0)
    style_id: int = Field(gt=0)
    unit_price: Decimal = Field(gt=0, max_digits=12, decimal_places=4)
    currency: str = Field(min_length=3, max_length=3, pattern="^[A-Z]{3}$")
    delivery_date: date
    items: list[OrderItemCreate] = Field(min_length=1)

    @field_validator("delivery_date")
    @classmethod
    def delivery_date_must_not_be_in_the_past(cls, value: date) -> date:
        if value < date.today():
            raise ValueError("Delivery date cannot be in the past")
        return value


class OrderItemOut(OrderItemCreate):
    id: int


class OrderOut(BaseModel):
    id: int
    order_no: str
    client_id: int
    client_name: str
    style_id: int
    style_no: str
    unit_price: Decimal
    currency: str
    delivery_date: date
    status: str
    created_at: datetime
    items: list[OrderItemOut]


class OrderStatusUpdate(BaseModel):
    status: Literal[
        "inquiry", "costed", "confirmed", "material_sourcing", "in_production",
        "quality_check", "shipped", "paid", "closed", "cancelled",
    ]


class OrderStatusOut(BaseModel):
    id: int
    old_status: str | None
    new_status: str
    changed_by: int
    changed_by_name: str
    changed_at: datetime
