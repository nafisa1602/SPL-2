"""CRUD APIs for FR-02 basic records."""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, selectinload

from app.database import get_db
from app.models.order import BomItem, Client, Material, Style, Supplier, Unit
from app.models.production import ProductionLine
from app.models.user import User
from app.schemas.records import (
    BomItemOut, ClientCreate, ClientOut, ClientUpdate, MaterialCreate, MaterialOut,
    MaterialUpdate, ProductionLineCreate, ProductionLineOut, ProductionLineUpdate,
    StyleCreate, StyleOut, StyleUpdate, SupplierCreate, SupplierOut, SupplierUpdate,
    UnitCreate, UnitOut, UnitUpdate,
)
from app.security import allow
from app.services import audit

router = APIRouter(prefix="/records", tags=["records"])

READ_RECORDS = ("administrator", "management", "merchandiser", "store_officer", "commercial_officer")
EDIT_RECORDS = ("administrator", "merchandiser", "store_officer", "commercial_officer")
READ_STYLES = ("administrator", "management", "merchandiser")
EDIT_STYLES = ("administrator", "merchandiser")
READ_LINES = ("administrator", "management", "production_officer")
EDIT_LINES = ("administrator", "production_officer")


def _ensure_unique(db: Session, model, field: str, value: str, record_id: int | None = None):
    stmt = select(model).where(getattr(model, field) == value)
    if record_id is not None:
        stmt = stmt.where(model.id != record_id)
    if db.scalar(stmt) is not None:
        raise HTTPException(409, f"A record with this {field.replace('_', ' ')} already exists")


def _audit(db: Session, user: User, action: str, row, old: dict | None, new: dict | None):
    audit.record(db, user.id, action, row, old, new)


def _save(db: Session):
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(409, "The change conflicts with an existing record") from exc


def _style_out(style: Style) -> StyleOut:
    return StyleOut(
        id=style.id,
        style_no=style.style_no,
        description=style.description,
        smv=style.smv,
        hs_code=style.hs_code,
        bom_items=[
            BomItemOut(
                id=item.id,
                material_id=item.material_id,
                material_name=item.material.name,
                unit_name=item.material.unit.name,
                consumption=item.consumption,
                consumption_basis=item.consumption_basis,
                shrinkage_percent=item.shrinkage_percent,
            )
            for item in style.bom_items
        ],
    )


@router.get("/clients", response_model=list[ClientOut])
def list_clients(db: Session = Depends(get_db), _: User = Depends(allow(*READ_RECORDS))):
    return list(db.scalars(select(Client).order_by(Client.company_name)))


@router.post("/clients", response_model=ClientOut, status_code=201)
def create_client(data: ClientCreate, db: Session = Depends(get_db), user: User = Depends(allow("administrator", "merchandiser"))):
    _ensure_unique(db, Client, "company_name", data.company_name)
    row = Client(**data.model_dump())
    db.add(row)
    db.flush()
    _audit(db, user, "create", row, None, ClientOut.model_validate(row).model_dump(mode="json"))
    _save(db)
    return row


@router.patch("/clients/{record_id}", response_model=ClientOut)
def update_client(record_id: int, data: ClientUpdate, db: Session = Depends(get_db), user: User = Depends(allow("administrator", "merchandiser"))):
    row = db.get(Client, record_id)
    if row is None:
        raise HTTPException(404, "Client not found")
    old = ClientOut.model_validate(row).model_dump(mode="json")
    changes = data.model_dump(exclude_unset=True)
    if changes.get("company_name"):
        _ensure_unique(db, Client, "company_name", changes["company_name"], record_id)
    for key, value in changes.items():
        setattr(row, key, value)
    db.flush()
    _audit(db, user, "update", row, old, ClientOut.model_validate(row).model_dump(mode="json"))
    _save(db)
    return row


@router.get("/suppliers", response_model=list[SupplierOut])
def list_suppliers(db: Session = Depends(get_db), _: User = Depends(allow(*READ_RECORDS))):
    return list(db.scalars(select(Supplier).order_by(Supplier.name)))


@router.post("/suppliers", response_model=SupplierOut, status_code=201)
def create_supplier(data: SupplierCreate, db: Session = Depends(get_db), user: User = Depends(allow(*EDIT_RECORDS))):
    _ensure_unique(db, Supplier, "name", data.name)
    row = Supplier(**data.model_dump())
    db.add(row)
    db.flush()
    _audit(db, user, "create", row, None, SupplierOut.model_validate(row).model_dump(mode="json"))
    _save(db)
    return row


@router.patch("/suppliers/{record_id}", response_model=SupplierOut)
def update_supplier(record_id: int, data: SupplierUpdate, db: Session = Depends(get_db), user: User = Depends(allow(*EDIT_RECORDS))):
    row = db.get(Supplier, record_id)
    if row is None:
        raise HTTPException(404, "Supplier not found")
    old = SupplierOut.model_validate(row).model_dump(mode="json")
    changes = data.model_dump(exclude_unset=True)
    if changes.get("name"):
        _ensure_unique(db, Supplier, "name", changes["name"], record_id)
    for key, value in changes.items():
        setattr(row, key, value)
    db.flush()
    _audit(db, user, "update", row, old, SupplierOut.model_validate(row).model_dump(mode="json"))
    _save(db)
    return row


@router.get("/units", response_model=list[UnitOut])
def list_units(db: Session = Depends(get_db), _: User = Depends(allow(*READ_RECORDS))):
    return list(db.scalars(select(Unit).order_by(Unit.name)))


@router.post("/units", response_model=UnitOut, status_code=201)
def create_unit(data: UnitCreate, db: Session = Depends(get_db), user: User = Depends(allow(*EDIT_RECORDS))):
    _ensure_unique(db, Unit, "name", data.name)
    row = Unit(**data.model_dump())
    db.add(row)
    db.flush()
    _audit(db, user, "create", row, None, UnitOut.model_validate(row).model_dump(mode="json"))
    _save(db)
    return row


@router.patch("/units/{record_id}", response_model=UnitOut)
def update_unit(record_id: int, data: UnitUpdate, db: Session = Depends(get_db), user: User = Depends(allow(*EDIT_RECORDS))):
    row = db.get(Unit, record_id)
    if row is None:
        raise HTTPException(404, "Unit not found")
    old = UnitOut.model_validate(row).model_dump(mode="json")
    changes = data.model_dump(exclude_unset=True)
    if changes.get("name"):
        _ensure_unique(db, Unit, "name", changes["name"], record_id)
    for key, value in changes.items():
        setattr(row, key, value)
    db.flush()
    _audit(db, user, "update", row, old, UnitOut.model_validate(row).model_dump(mode="json"))
    _save(db)
    return row


@router.get("/materials", response_model=list[MaterialOut])
def list_materials(db: Session = Depends(get_db), _: User = Depends(allow(*READ_RECORDS))):
    rows = db.scalars(select(Material).options(selectinload(Material.unit)).order_by(Material.name))
    return [MaterialOut(id=row.id, name=row.name, category=row.category, unit_id=row.unit_id, unit_name=row.unit.name, hs_code=row.hs_code) for row in rows]


@router.post("/materials", response_model=MaterialOut, status_code=201)
def create_material(data: MaterialCreate, db: Session = Depends(get_db), user: User = Depends(allow(*EDIT_RECORDS))):
    if db.get(Unit, data.unit_id) is None:
        raise HTTPException(422, "Choose an existing unit")
    row = Material(**data.model_dump())
    db.add(row)
    db.flush()
    out = MaterialOut(id=row.id, name=row.name, category=row.category, unit_id=row.unit_id, unit_name=row.unit.name, hs_code=row.hs_code)
    _audit(db, user, "create", row, None, out.model_dump(mode="json"))
    _save(db)
    return out


@router.patch("/materials/{record_id}", response_model=MaterialOut)
def update_material(record_id: int, data: MaterialUpdate, db: Session = Depends(get_db), user: User = Depends(allow(*EDIT_RECORDS))):
    row = db.get(Material, record_id)
    if row is None:
        raise HTTPException(404, "Material not found")
    old = MaterialOut(id=row.id, name=row.name, category=row.category, unit_id=row.unit_id, unit_name=row.unit.name, hs_code=row.hs_code).model_dump(mode="json")
    changes = data.model_dump(exclude_unset=True)
    if changes.get("unit_id") is not None and db.get(Unit, changes["unit_id"]) is None:
        raise HTTPException(422, "Choose an existing unit")
    for key, value in changes.items():
        setattr(row, key, value)
    db.flush()
    out = MaterialOut(id=row.id, name=row.name, category=row.category, unit_id=row.unit_id, unit_name=row.unit.name, hs_code=row.hs_code)
    _audit(db, user, "update", row, old, out.model_dump(mode="json"))
    _save(db)
    return out


@router.get("/styles", response_model=list[StyleOut])
def list_styles(db: Session = Depends(get_db), _: User = Depends(allow(*READ_STYLES))):
    rows = db.scalars(select(Style).options(selectinload(Style.bom_items).selectinload(BomItem.material).selectinload(Material.unit)).order_by(Style.style_no))
    return [_style_out(row) for row in rows]


def _check_bom(db: Session, items):
    ids = [item.material_id for item in items]
    if len(ids) != len(set(ids)):
        raise HTTPException(422, "Each material can appear only once in a style BOM")
    existing = set(db.scalars(select(Material.id).where(Material.id.in_(ids)))) if ids else set()
    if existing != set(ids):
        raise HTTPException(422, "Choose an existing material for every BOM row")


def _snapshot_style(row: Style):
    return _style_out(row).model_dump(mode="json")


@router.post("/styles", response_model=StyleOut, status_code=201)
def create_style(data: StyleCreate, db: Session = Depends(get_db), user: User = Depends(allow(*EDIT_STYLES))):
    _ensure_unique(db, Style, "style_no", data.style_no)
    _check_bom(db, data.bom_items)
    row = Style(style_no=data.style_no, description=data.description, smv=data.smv, hs_code=data.hs_code)
    row.bom_items = [BomItem(**item.model_dump()) for item in data.bom_items]
    db.add(row)
    db.flush()
    db.refresh(row)
    out = _snapshot_style(row)
    _audit(db, user, "create", row, None, out)
    _save(db)
    return out


@router.patch("/styles/{record_id}", response_model=StyleOut)
def update_style(record_id: int, data: StyleUpdate, db: Session = Depends(get_db), user: User = Depends(allow(*EDIT_STYLES))):
    row = db.scalar(select(Style).where(Style.id == record_id).options(selectinload(Style.bom_items).selectinload(BomItem.material).selectinload(Material.unit)))
    if row is None:
        raise HTTPException(404, "Style not found")
    old = _snapshot_style(row)
    changes = data.model_dump(exclude_unset=True, exclude={"bom_items"})
    if changes.get("style_no"):
        _ensure_unique(db, Style, "style_no", changes["style_no"], record_id)
    for key, value in changes.items():
        setattr(row, key, value)
    if data.bom_items is not None:
        _check_bom(db, data.bom_items)
        row.bom_items = []
        db.flush()
        row.bom_items = [BomItem(**item.model_dump()) for item in data.bom_items]
    db.flush()
    db.expire(row, ["bom_items"])
    db.refresh(row)
    out = _snapshot_style(row)
    _audit(db, user, "update", row, old, out)
    _save(db)
    return out


@router.get("/production-lines", response_model=list[ProductionLineOut])
def list_production_lines(db: Session = Depends(get_db), _: User = Depends(allow(*READ_LINES))):
    return list(db.scalars(select(ProductionLine).order_by(ProductionLine.name)))


@router.post("/production-lines", response_model=ProductionLineOut, status_code=201)
def create_production_line(data: ProductionLineCreate, db: Session = Depends(get_db), user: User = Depends(allow(*EDIT_LINES))):
    _ensure_unique(db, ProductionLine, "name", data.name)
    row = ProductionLine(**data.model_dump())
    db.add(row)
    db.flush()
    _audit(db, user, "create", row, None, ProductionLineOut.model_validate(row).model_dump(mode="json"))
    _save(db)
    return row


@router.patch("/production-lines/{record_id}", response_model=ProductionLineOut)
def update_production_line(record_id: int, data: ProductionLineUpdate, db: Session = Depends(get_db), user: User = Depends(allow(*EDIT_LINES))):
    row = db.get(ProductionLine, record_id)
    if row is None:
        raise HTTPException(404, "Production line not found")
    old = ProductionLineOut.model_validate(row).model_dump(mode="json")
    changes = data.model_dump(exclude_unset=True)
    if changes.get("name"):
        _ensure_unique(db, ProductionLine, "name", changes["name"], record_id)
    for key, value in changes.items():
        setattr(row, key, value)
    db.flush()
    _audit(db, user, "update", row, old, ProductionLineOut.model_validate(row).model_dump(mode="json"))
    _save(db)
    return row
