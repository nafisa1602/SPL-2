"""Column types used again and again, so every table stores money the same way."""

from datetime import datetime, timezone
from decimal import Decimal
from typing import Annotated

from sqlalchemy import DateTime, Numeric, String
from sqlalchemy.orm import mapped_column

ID = Annotated[int, mapped_column(primary_key=True)]
Name = Annotated[str, mapped_column(String(120))]
Code = Annotated[str, mapped_column(String(50))]
Currency = Annotated[str, mapped_column(String(3))]  # USD, BDT
Money = Annotated[Decimal, mapped_column(Numeric(14, 2))]
Price = Annotated[Decimal, mapped_column(Numeric(12, 4))]  # price of one unit
Quantity = Annotated[Decimal, mapped_column(Numeric(14, 3))]
Rate = Annotated[Decimal, mapped_column(Numeric(12, 6))]  # exchange rate
Percent = Annotated[Decimal, mapped_column(Numeric(6, 3))]


def now() -> datetime:
    return datetime.now(timezone.utc)


CreatedAt = Annotated[datetime, mapped_column(DateTime(timezone=True), default=now)]
