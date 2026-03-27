from typing import Any, Dict, List, Optional

from app import db
from app.models.order_item import OrderItem


def list_order_items(order_id: Optional[int] = None) -> List[OrderItem]:
    query = OrderItem.query
    if order_id is not None:
        query = query.filter_by(order_id=order_id)
    return query.order_by(OrderItem.id.asc()).all()


def get_order_item(order_item_id: int) -> Optional[OrderItem]:
    return db.session.get(OrderItem, order_item_id)


def create_order_item(data: Dict[str, Any]) -> OrderItem:
    order_item = OrderItem(
        quantity=data["quantity"],
        price=data["price"],
        order_id=data["order_id"],
        product_id=data["product_id"],
    )
    db.session.add(order_item)
    db.session.commit()
    return order_item


def update_order_item(order_item_id: int, data: Dict[str, Any]) -> Optional[OrderItem]:
    order_item = get_order_item(order_item_id)
    if not order_item:
        return None

    for field in ("quantity", "price", "order_id", "product_id"):
        if field in data:
            setattr(order_item, field, data[field])

    db.session.commit()
    return order_item


def delete_order_item(order_item_id: int) -> bool:
    order_item = get_order_item(order_item_id)
    if not order_item:
        return False

    db.session.delete(order_item)
    db.session.commit()
    return True


def add_or_increment_item(order_id: int, product_id: int, quantity: int, price: float) -> OrderItem:
    """Add a new order item or increment quantity if product already exists."""
    order_item = OrderItem.query.filter_by(order_id=order_id, product_id=product_id).first()
    if order_item:
        order_item.quantity += quantity
        order_item.price = price
    else:
        order_item = OrderItem(order_id=order_id, product_id=product_id, quantity=quantity, price=price)
        db.session.add(order_item)

    db.session.commit()
    return order_item
