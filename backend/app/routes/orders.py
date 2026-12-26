"""Basic order entry with size and colour quantities."""

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, selectinload

from app.database import get_db
from app.models.order import Client, Order, OrderItem, OrderStatusHistory, Style
from app.models.user import User
from app.schemas.order import OrderCreate, OrderItemOut, OrderOut, OrderStatusOut, OrderStatusUpdate
from app.security import allow
from app.services import audit

router = APIRouter(tags=["orders"])
READ_ORDERS = (
    "administrator", "management", "merchandiser", "store_officer",
    "production_officer", "commercial_officer", "accountant", "client",
)
STATUS_TRANSITIONS = {
    "inquiry": {"costed", "cancelled"},
    "costed": {"inquiry", "confirmed", "cancelled"},
    "confirmed": {"material_sourcing", "cancelled"},
    "material_sourcing": {"in_production", "cancelled"},
    "in_production": {"quality_check", "cancelled"},
    "quality_check": {"shipped", "in_production", "cancelled"},
    "shipped": {"paid"},
    "paid": {"closed"},
    "closed": set(),
    "cancelled": set(),
}
STATUS_ROLES = {
    "costed": {"administrator", "management", "merchandiser"},
    "confirmed": {"administrator", "management", "merchandiser"},
    "material_sourcing": {"administrator", "management", "merchandiser"},
    "in_production": {"administrator", "management", "production_officer"},
    "quality_check": {"administrator", "management", "production_officer"},
    "shipped": {"administrator", "management", "commercial_officer"},
    "paid": {"administrator", "management", "commercial_officer", "accountant"},
    "closed": {"administrator", "management", "accountant"},
    "cancelled": {"administrator", "management", "merchandiser"},
    "inquiry": {"administrator", "management", "merchandiser"},
}
STATUS_WRITERS = (
    "administrator", "management", "merchandiser", "production_officer",
    "commercial_officer", "accountant",
)


def _order_out(row: Order) -> OrderOut:
    return OrderOut(
        id=row.id,
        order_no=row.order_no,
        client_id=row.client_id,
        client_name=row.client.company_name,
        style_id=row.style_id,
        style_no=row.style.style_no,
        unit_price=row.unit_price,
        currency=row.currency,
        delivery_date=row.delivery_date,
        status=row.status,
        created_at=row.created_at,
        items=[OrderItemOut(id=item.id, size=item.size, colour=item.colour, pieces=item.pieces) for item in row.items],
    )


def _load_orders():
    return select(Order).options(
        selectinload(Order.client), selectinload(Order.style), selectinload(Order.items)
    )


@router.get("/orders", response_model=list[OrderOut])
def list_orders(
    q: str | None = Query(default=None, max_length=160),
    status: str | None = Query(default=None, max_length=30),
    db: Session = Depends(get_db),
    user: User = Depends(allow(*READ_ORDERS)),
):
    stmt = _load_orders().join(Order.client).join(Order.style).outerjoin(Order.items)
    if q and q.strip():
        pattern = f"%{q.strip()}%"
        stmt = stmt.where(
            or_(
                Order.order_no.ilike(pattern),
                Order.status.ilike(pattern),
                Client.company_name.ilike(pattern),
                Style.style_no.ilike(pattern),
                OrderItem.size.ilike(pattern),
                OrderItem.colour.ilike(pattern),
            )
        )
    if status:
        if status not in STATUS_TRANSITIONS:
            raise HTTPException(422, "Unknown order status")
        stmt = stmt.where(Order.status == status)
    if user.role.name == "client":
        if user.client_id is None:
            return []
        stmt = stmt.where(Order.client_id == user.client_id)
    rows = db.scalars(stmt.distinct().order_by(Order.id.desc()))
    return [_order_out(row) for row in rows]


@router.post("/orders", response_model=OrderOut, status_code=201)
def create_order(
    data: OrderCreate,
    db: Session = Depends(get_db),
    user: User = Depends(allow("administrator", "merchandiser")),
):
    order_no = data.order_no.strip()
    if not order_no:
        raise HTTPException(422, "Order number cannot be blank")
    if db.scalar(select(Order.id).where(Order.order_no == order_no)) is not None:
        raise HTTPException(409, "This order number is already used")
    client = db.get(Client, data.client_id)
    style = db.get(Style, data.style_id)
    if client is None:
        raise HTTPException(422, "Choose an existing client")
    if style is None:
        raise HTTPException(422, "Choose an existing style")
    variant_keys = [(item.size.strip().casefold(), item.colour.strip().casefold()) for item in data.items]
    if any(not size or not colour for size, colour in variant_keys):
        raise HTTPException(422, "Size and colour are required for every order row")
    if len(variant_keys) != len(set(variant_keys)):
        raise HTTPException(422, "Each size and colour combination can appear only once")

    row = Order(
        order_no=order_no,
        client_id=data.client_id,
        style_id=data.style_id,
        unit_price=data.unit_price,
        currency=data.currency,
        delivery_date=data.delivery_date,
        created_by=user.id,
        items=[
            OrderItem(size=item.size.strip(), colour=item.colour.strip(), pieces=item.pieces)
            for item in data.items
        ],
    )
    db.add(row)
    try:
        db.flush()
        output = _order_out(row)
        initial_status = OrderStatusHistory(
            order_id=row.id,
            old_status=None,
            new_status=row.status,
            changed_by=user.id,
        )
        db.add(initial_status)
        db.flush()
        audit.record(db, user.id, "create", row, None, output.model_dump(mode="json"))
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(409, "The order conflicts with an existing record") from exc
    return output


def _visible_order(db: Session, order_id: int, user: User) -> Order:
    order = db.get(Order, order_id)
    if order is None:
        raise HTTPException(404, "Order not found")
    if user.role.name == "client" and order.client_id != user.client_id:
        raise HTTPException(404, "Order not found")
    return order


@router.get("/orders/{order_id}/status-history", response_model=list[OrderStatusOut])
def get_order_status_history(
    order_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(allow(*READ_ORDERS)),
):
    _visible_order(db, order_id, user)
    rows = db.execute(
        select(OrderStatusHistory, User.name)
        .join(User, OrderStatusHistory.changed_by == User.id)
        .where(OrderStatusHistory.order_id == order_id)
        .order_by(OrderStatusHistory.id)
    ).all()
    return [
        OrderStatusOut(
            id=history.id,
            old_status=history.old_status,
            new_status=history.new_status,
            changed_by=history.changed_by,
            changed_by_name=name,
            changed_at=history.changed_at,
        )
        for history, name in rows
    ]


@router.post("/orders/{order_id}/status", response_model=OrderOut)
def change_order_status(
    order_id: int,
    data: OrderStatusUpdate,
    db: Session = Depends(get_db),
    user: User = Depends(allow(*STATUS_WRITERS)),
):
    order = _visible_order(db, order_id, user)
    if user.role.name not in STATUS_ROLES[data.status]:
        raise HTTPException(403, "Your role cannot set this order status")
    allowed = STATUS_TRANSITIONS[order.status]
    if data.status not in allowed:
        raise HTTPException(409, f"Order cannot move from {order.status} to {data.status}")
    old_status = order.status
    order.status = data.status
    history = OrderStatusHistory(
        order_id=order.id,
        old_status=old_status,
        new_status=data.status,
        changed_by=user.id,
    )
    db.add(history)
    db.flush()
    audit.record(
        db,
        user.id,
        "update",
        history,
        {"old_status": old_status},
        {"new_status": data.status},
    )
    db.commit()
    db.refresh(order)
    return _order_out(order)
