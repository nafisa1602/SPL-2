"""Request and response shapes for the FR-02 basic records."""

from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, ConfigDict, EmailStr, Field


class ClientCreate(BaseModel):
    company_name: str = Field(min_length=1, max_length=120)
    country: str = Field(min_length=1, max_length=120)
    contact_person: str | None = Field(default=None, max_length=120)
    email: EmailStr | None = None


class ClientUpdate(BaseModel):
    company_name: str | None = Field(default=None, min_length=1, max_length=120)
    country: str | None = Field(default=None, min_length=1, max_length=120)
    contact_person: str | None = Field(default=None, max_length=120)
    email: EmailStr | None = None


class ClientOut(ClientCreate):
    model_config = ConfigDict(from_attributes=True)
    id: int


class SupplierCreate(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    country: str = Field(min_length=1, max_length=120)


class SupplierUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=120)
    country: str | None = Field(default=None, min_length=1, max_length=120)


class SupplierOut(SupplierCreate):
    model_config = ConfigDict(from_attributes=True)
    id: int


class UnitCreate(BaseModel):
    name: str = Field(min_length=1, max_length=50)


class UnitUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=50)


class UnitOut(UnitCreate):
    model_config = ConfigDict(from_attributes=True)
    id: int


class MaterialCreate(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    category: Literal["fabric", "trim", "packing"]
    unit_id: int = Field(gt=0)
    hs_code: str | None = Field(default=None, max_length=12)


class MaterialUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=120)
    category: Literal["fabric", "trim", "packing"] | None = None
    unit_id: int | None = Field(default=None, gt=0)
    hs_code: str | None = Field(default=None, max_length=12)


class MaterialOut(MaterialCreate):
    model_config = ConfigDict(from_attributes=True)
    id: int
    unit_name: str


class BomItemInput(BaseModel):
    material_id: int = Field(gt=0)
    consumption: Decimal = Field(gt=0, max_digits=14, decimal_places=3)
    consumption_basis: Literal["per_piece", "per_dozen"]


class BomItemOut(BomItemInput):
    id: int
    material_name: str
    unit_name: str


class StyleCreate(BaseModel):
    style_no: str = Field(min_length=1, max_length=50)
    description: str = Field(min_length=1, max_length=255)
    smv: Decimal | None = Field(default=None, gt=0, max_digits=14, decimal_places=3)
    hs_code: str | None = Field(default=None, max_length=12)
    bom_items: list[BomItemInput] = Field(min_length=1)


class StyleUpdate(BaseModel):
    style_no: str | None = Field(default=None, min_length=1, max_length=50)
    description: str | None = Field(default=None, min_length=1, max_length=255)
    smv: Decimal | None = Field(default=None, gt=0, max_digits=14, decimal_places=3)
    hs_code: str | None = Field(default=None, max_length=12)
    bom_items: list[BomItemInput] | None = Field(default=None, min_length=1)


class StyleOut(BaseModel):
    id: int
    style_no: str
    description: str
    smv: Decimal | None
    hs_code: str | None
    bom_items: list[BomItemOut]


class ProductionLineCreate(BaseModel):
    name: str = Field(min_length=1, max_length=120)


class ProductionLineUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=120)


class ProductionLineOut(ProductionLineCreate):
    model_config = ConfigDict(from_attributes=True)
    id: int
