from typing import Any, Dict, List, Optional

from app import db
from app.models.cart_item import CartItem


def list_cart_items(cart_id: Optional[int] = None) -> List[CartItem]:
    query = CartItem.query
    if cart_id is not None:
        query = query.filter_by(cart_id=cart_id)
    return query.order_by(CartItem.id.asc()).all()


def get_cart_item(cart_item_id: int) -> Optional[CartItem]:
    return db.session.get(CartItem, cart_item_id)


def create_cart_item(data: Dict[str, Any]) -> CartItem:
    cart_item = CartItem(
        quantity=data["quantity"],
        cart_id=data["cart_id"],
        product_id=data["product_id"],
    )
    db.session.add(cart_item)
    db.session.commit()
    return cart_item


def update_cart_item(cart_item_id: int, data: Dict[str, Any]) -> Optional[CartItem]:
    cart_item = get_cart_item(cart_item_id)
    if not cart_item:
        return None

    for field in ("quantity", "cart_id", "product_id"):
        if field in data:
            setattr(cart_item, field, data[field])

    db.session.commit()
    return cart_item


def delete_cart_item(cart_item_id: int) -> bool:
    cart_item = get_cart_item(cart_item_id)
    if not cart_item:
        return False

    db.session.delete(cart_item)
    db.session.commit()
    return True


def upsert_cart_item(cart_id: int, product_id: int, quantity: int) -> CartItem:
    """Ensure a cart item exists for the product, updating quantity if needed."""
    cart_item = CartItem.query.filter_by(cart_id=cart_id, product_id=product_id).first()
    if cart_item:
        cart_item.quantity = quantity
    else:
        cart_item = CartItem(cart_id=cart_id, product_id=product_id, quantity=quantity)
        db.session.add(cart_item)

    db.session.commit()
    return cart_item
