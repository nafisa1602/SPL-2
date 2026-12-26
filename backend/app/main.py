"""Starts the app and connects the routes."""

from fastapi import FastAPI

from app import models  # noqa: F401  (loads every table)
from app.routes import auth, costing, costs, records, users

app = FastAPI(title="Cost Runner")
app.include_router(auth.router)
app.include_router(users.router)
app.include_router(costing.router)
app.include_router(costs.router)
app.include_router(records.router)


@app.get("/health")
def health():
    """Quick check that the server is running."""
    return {"status": "ok"}
