"""1.7 Market data and forecast."""

from datetime import date

from sqlalchemy import ForeignKey, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base
from app.models.types import ID, Code, CreatedAt, Currency, Name, Price, Rate


class DataSource(Base):
    __tablename__ = "data_sources"

    id: Mapped[ID]
    name: Mapped[Name] = mapped_column(unique=True)
    url: Mapped[str] = mapped_column(String(500))


class CrawlRun(Base):
    """One attempt to collect data, successful or not."""

    __tablename__ = "crawl_runs"

    id: Mapped[ID]
    source_id: Mapped[int] = mapped_column(ForeignKey("data_sources.id"))
    status: Mapped[Code]  # success, failed
    message: Mapped[str | None] = mapped_column(String(500))
    started_at: Mapped[CreatedAt]


class ExchangeRate(Base):
    __tablename__ = "exchange_rates"
    __table_args__ = (UniqueConstraint("currency", "rate_date"),)

    id: Mapped[ID]
    currency: Mapped[Currency]
    rate_date: Mapped[date]
    rate_bdt: Mapped[Rate]  # 1 unit of the currency in BDT
    crawl_run_id: Mapped[int | None] = mapped_column(ForeignKey("crawl_runs.id"))  # empty = by hand


class MarketPrice(Base):
    __tablename__ = "market_prices"
    __table_args__ = (UniqueConstraint("item", "price_date"),)

    id: Mapped[ID]
    item: Mapped[Code]  # cotton, diesel, electricity
    price_date: Mapped[date]
    price: Mapped[Price]
    currency: Mapped[Currency]
    crawl_run_id: Mapped[int | None] = mapped_column(ForeignKey("crawl_runs.id"))  # empty = by hand
