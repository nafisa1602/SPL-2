"""Importing this package loads every table, so the database knows them all."""

from app.models import cost, costing, export, market, order, production, purchase, user

__all__ = ["cost", "costing", "export", "market", "order", "production", "purchase", "user"]
