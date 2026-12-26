"""What the costing API receives."""

from decimal import Decimal

from pydantic import BaseModel, Field


class CostingInput(BaseModel):
    """What the user must send. FastAPI rejects wrong values automatically."""

    pieces: int = Field(gt=0, examples=[7891])
    unit_price: Decimal = Field(gt=0, examples=["4.75"])
    material_cost: Decimal = Field(ge=0, examples=["23999.53"])
    wash_per_dozen: Decimal = Field(ge=0, examples=["4.50"])
    cm_per_dozen: Decimal = Field(ge=0, examples=["13.00"])
    additional_percent: Decimal = Field(ge=0, le=100, examples=["7"])
