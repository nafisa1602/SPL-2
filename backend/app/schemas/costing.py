"""What the costing API receives and sends back."""

from datetime import datetime
from decimal import Decimal
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

# The digit limits match the table columns in app/models/types.py.
PriceIn = Annotated[Decimal, Field(ge=0, max_digits=12, decimal_places=4)]
PercentIn = Annotated[Decimal, Field(ge=0, le=100, max_digits=6, decimal_places=3)]
Basis = Literal["yard", "kg", "piece", "dozen"]


class CostingInput(BaseModel):
    """What the user must send. FastAPI rejects wrong values automatically."""

    pieces: int = Field(gt=0, examples=[7891])
    unit_price: Decimal = Field(gt=0, examples=["4.75"])
    material_cost: Decimal = Field(ge=0, examples=["23999.53"])
    wash_per_dozen: Decimal = Field(ge=0, examples=["4.50"])
    cm_per_dozen: Decimal = Field(ge=0, examples=["13.00"])
    additional_percent: Decimal = Field(ge=0, le=100, examples=["7"])


class LineInput(BaseModel):
    """One material or other cost. With the basis "dozen", quantity is still in pieces."""

    material_id: int | None = None  # empty for other costs
    description: str = Field(min_length=1, max_length=120)
    quantity: Decimal = Field(gt=0, max_digits=14, decimal_places=3)
    price: Decimal = Field(gt=0, max_digits=12, decimal_places=4)
    price_basis: Basis


class SheetInput(BaseModel):
    """The costing sheet as the merchandiser fills it in. Prices are in the order's currency."""

    lines: list[LineInput] = Field(min_length=1)
    wash_per_dozen: PriceIn = Decimal(0)
    cm_method: Literal["per_dozen", "smv"] = "per_dozen"
    cm_per_dozen: PriceIn | None = None
    cost_per_minute: PriceIn | None = None
    efficiency_percent: PercentIn | None = None
    additional_percent: PercentIn = Decimal(0)
    exchange_rate_used: Decimal = Field(gt=0, max_digits=12, decimal_places=6)

    @model_validator(mode="after")
    def cm_method_has_its_values(self):
        if self.cm_method == "per_dozen" and self.cm_per_dozen is None:
            raise ValueError("Enter the CM rate per dozen")
        if self.cm_method == "smv" and (self.cost_per_minute is None or not self.efficiency_percent):
            raise ValueError("Enter the cost per minute and the efficiency")
        return self


class KnitInput(BaseModel):
    """Garment measurements in cm, for knit fabric."""

    body_length: Decimal = Field(gt=0)
    sleeve_length: Decimal = Field(ge=0)
    length_allowance: Decimal = Field(ge=0)
    half_chest: Decimal = Field(gt=0)
    chest_allowance: Decimal = Field(ge=0)
    gsm: Decimal = Field(gt=0)
    pieces: int = Field(gt=0)
    shrinkage_percent: Decimal = Field(default=Decimal(0), ge=0, lt=100)


class KnitOut(BaseModel):
    kg_per_dozen: Decimal
    quantity: Decimal  # kg to book for the whole order


class ResultOut(BaseModel):
    order_value: Decimal
    material_cost: Decimal
    washing: Decimal
    cm: Decimal
    additional: Decimal
    planned_cost: Decimal
    planned_profit: Decimal
    cost_per_piece: Decimal
    profit_per_piece: Decimal
    is_loss: bool


class StartLineOut(BaseModel):
    material_id: int
    description: str
    category: str
    quantity: Decimal
    shrinkage_percent: Decimal
    price_basis: Basis
    price_choices: list[Basis]


class StartOut(BaseModel):
    """What the system already knows before the merchandiser starts."""

    pieces: int
    unit_price: Decimal
    currency: str
    smv: Decimal | None
    lines: list[StartLineOut]


class LineOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    material_id: int | None
    description: str
    quantity: Decimal
    price: Decimal
    price_basis: Basis
    amount: Decimal


class SheetOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    order_id: int
    version: int
    status: str
    pieces: int
    unit_price: Decimal
    wash_per_dozen: Decimal
    cm_method: str
    cm_per_dozen: Decimal | None
    smv: Decimal | None
    cost_per_minute: Decimal | None
    efficiency_percent: Decimal | None
    additional_percent: Decimal
    exchange_rate_used: Decimal
    comment: str | None
    created_at: datetime
    lines: list[LineOut]
    result: ResultOut
