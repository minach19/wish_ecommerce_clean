from datetime import datetime
from typing import Any, Dict, List, Optional

from app import db
from app.models.order import Order

ORDER_STATUSES = [
    "Awaiting Shipment",
    "Confirmed",
    "Processing",
    "Shipped",
    "In Transit",
    "Out for Delivery",
    "Delivered",
]


def list_orders() -> List[Order]:
    return Order.query.order_by(Order.date.desc()).all()


def list_orders_for_user(user_id: int) -> List[Order]:
    return Order.query.filter_by(user_id=user_id).order_by(Order.date.desc()).all()


def get_order(order_id: int) -> Optional[Order]:
    return Order.query.get(order_id)


def create_order(data: Dict[str, Any]) -> Order:
    order = Order(
        user_id=data["user_id"],
        total_price=data.get("total_price"),
        date=data.get("date", datetime.utcnow()),
        status=data.get("status", "Awaiting Shipment"),
    )
    db.session.add(order)
    db.session.commit()
    return order


def update_order(order_id: int, data: Dict[str, Any]) -> Optional[Order]:
    order = get_order(order_id)
    if not order:
        return None

    for field in ("total_price", "user_id", "status"):
        if field in data:
            setattr(order, field, data[field])

    if "date" in data:
        order.date = data["date"] or order.date

    db.session.commit()
    return order


def delete_order(order_id: int) -> bool:
    order = get_order(order_id)
    if not order:
        return False

    db.session.delete(order)
    db.session.commit()
    return True


def recalculate_order_total(order_id: int) -> Optional[Order]:
    order = get_order(order_id)
    if not order:
        return None

    order.total_price = sum(item.price * item.quantity for item in order.items)
    db.session.commit()
    return order
