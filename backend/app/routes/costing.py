"""Costing calculator."""

from fastapi import APIRouter, Depends

from app.schemas.costing import CostingInput
from app.security import allow
from app.services.costing import planned_result

router = APIRouter(prefix="/costing", tags=["costing"])


# Only roles that may see profit can use the calculator.
@router.post(
    "/calculate",
    dependencies=[Depends(allow("merchandiser", "management", "accountant"))],
)
def calculate(data: CostingInput):
    """Show the planned cost and profit of an order."""
    return planned_result(**data.model_dump())
