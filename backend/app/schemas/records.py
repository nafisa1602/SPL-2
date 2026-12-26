"""Request and response shapes for the FR-02 basic records."""

from decimal import Decimal
from typing import ClassVar, Literal

from pydantic import BaseModel, ConfigDict, EmailStr, Field, model_validator


class NonNullPatch(BaseModel):
    """Reject explicit null for fields that map to non-null database columns."""

    required_on_patch: ClassVar[frozenset[str]] = frozenset()

    @model_validator(mode="before")
    @classmethod
    def reject_explicit_nulls(cls, values):
        if isinstance(values, dict):
            null_fields = cls.required_on_patch.intersection(
                field for field, value in values.items() if value is None
            )
            if null_fields:
                names = ", ".join(sorted(null_fields))
                raise ValueError(f"These fields cannot be null: {names}")
        return values


class ClientCreate(BaseModel):
    company_name: str = Field(min_length=1, max_length=120)
    country: str = Field(min_length=1, max_length=120)
    contact_person: str | None = Field(default=None, max_length=120)
    email: EmailStr | None = None


class ClientUpdate(NonNullPatch):
    required_on_patch = frozenset({"company_name", "country"})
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


class SupplierUpdate(NonNullPatch):
    required_on_patch = frozenset({"name", "country"})
    name: str | None = Field(default=None, min_length=1, max_length=120)
    country: str | None = Field(default=None, min_length=1, max_length=120)


class SupplierOut(SupplierCreate):
    model_config = ConfigDict(from_attributes=True)
    id: int


class UnitCreate(BaseModel):
    name: str = Field(min_length=1, max_length=50)


class UnitUpdate(NonNullPatch):
    required_on_patch = frozenset({"name"})
    name: str | None = Field(default=None, min_length=1, max_length=50)


class UnitOut(UnitCreate):
    model_config = ConfigDict(from_attributes=True)
    id: int


class MaterialCreate(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    category: Literal["fabric", "trim", "packing"]
    unit_id: int = Field(gt=0)
    hs_code: str | None = Field(default=None, max_length=12)


class MaterialUpdate(NonNullPatch):
    required_on_patch = frozenset({"name", "category", "unit_id"})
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
    shrinkage_percent: Decimal = Field(default=Decimal("0"), ge=0, lt=100, max_digits=6, decimal_places=3)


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


class StyleUpdate(NonNullPatch):
    required_on_patch = frozenset({"style_no", "description"})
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


class ProductionLineUpdate(NonNullPatch):
    required_on_patch = frozenset({"name"})
    name: str | None = Field(default=None, min_length=1, max_length=120)


class ProductionLineOut(ProductionLineCreate):
    model_config = ConfigDict(from_attributes=True)
    id: int
