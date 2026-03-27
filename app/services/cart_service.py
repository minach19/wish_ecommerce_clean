from typing import Any, Dict, List, Optional

from app import db
from app.models.cart import Cart
from app.models.cart_item import CartItem
from app.models.product import Product


def list_carts() -> List[Cart]:
    return Cart.query.order_by(Cart.id.asc()).all()


def get_cart(cart_id: int) -> Optional[Cart]:
    return db.session.get(Cart, cart_id)


def get_cart_by_user(user_id: int) -> Optional[Cart]:
    return Cart.query.filter_by(user_id=user_id).first()


def create_cart(user_id: int) -> Cart:
    cart = Cart(user_id=user_id)
    db.session.add(cart)
    db.session.commit()
    return cart


def get_or_create_cart(user_id: int) -> Cart:
    cart = get_cart_by_user(user_id)
    if not cart:
        cart = create_cart(user_id)
    return cart


def update_cart(cart_id: int, data: Dict[str, Any]) -> Optional[Cart]:
    cart = get_cart(cart_id)
    if not cart:
        return None

    if "user_id" in data:
        cart.user_id = data["user_id"]

    db.session.commit()
    return cart


def delete_cart(cart_id: int) -> bool:
    cart = get_cart(cart_id)
    if not cart:
        return False

    db.session.delete(cart)
    db.session.commit()
    return True


def clear_cart(cart_id: int) -> bool:
    cart = get_cart(cart_id)
    if not cart:
        return False

    CartItem.query.filter_by(cart_id=cart_id).delete(synchronize_session=False)
    db.session.commit()
    return True


def add_item(user_id: int, product: Product, quantity: int = 1, size: str = "M") -> Cart:
    cart = get_or_create_cart(user_id)
    quantity = max(1, quantity)
    size = (size or "M").strip().upper()[:10] or "M"
    cart_item = CartItem.query.filter_by(cart_id=cart.id, product_id=product.id, size=size).first()
    if cart_item:
        cart_item.quantity += quantity
    else:
        cart_item = CartItem(cart_id=cart.id, product_id=product.id, quantity=quantity, size=size)
        db.session.add(cart_item)
    db.session.commit()
    return cart


def update_item_quantity(cart_id: int, cart_item_id: int, quantity: int) -> Optional[CartItem]:
    cart_item = CartItem.query.filter_by(cart_id=cart_id, id=cart_item_id).first()
    if not cart_item:
        return None

    if quantity <= 0:
        db.session.delete(cart_item)
    else:
        cart_item.quantity = quantity
    db.session.commit()
    return cart_item


def update_item_size(cart_id: int, cart_item_id: int, size: str) -> Optional[CartItem]:
    cart_item = CartItem.query.filter_by(cart_id=cart_id, id=cart_item_id).first()
    if not cart_item:
        return None

    cart_item.size = (size or "M").strip().upper()[:10] or "M"
    db.session.commit()
    return cart_item


def remove_item(cart_id: int, cart_item_id: int) -> bool:
    cart_item = CartItem.query.filter_by(cart_id=cart_id, id=cart_item_id).first()
    if not cart_item:
        return False

    db.session.delete(cart_item)
    db.session.commit()
    return True


def cart_item_count(cart: Optional[Cart]) -> int:
    if not cart or not cart.items:
        return 0
    return sum(item.quantity for item in cart.items)
