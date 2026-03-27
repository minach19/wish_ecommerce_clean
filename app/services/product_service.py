from typing import Any, Dict, List, Optional

from app import db
from app.models.product import Product
from .validation import validate_product_payload
from sqlalchemy import func
from app.models.order_item import OrderItem


def list_products() -> List[Product]:
    return Product.query.order_by(Product.name.asc()).all()


def list_best_sellers(limit: int = 4) -> List[Product]:
    ranked_products = (
        db.session.query(Product)
        .join(OrderItem, OrderItem.product_id == Product.id)
        .group_by(Product.id)
        .order_by(func.sum(OrderItem.quantity).desc(), Product.name.asc())
        .limit(limit)
        .all()
    )

    if ranked_products:
        return ranked_products

    return Product.query.order_by(Product.id.desc()).limit(limit).all()


def list_products_filtered(search: str = "", sort: str = "name_asc") -> List[Product]:
    query = Product.query

    normalized_search = str(search or "").strip()
    if normalized_search:
        like_value = f"%{normalized_search}%"
        query = query.filter(Product.name.ilike(like_value))

    sort_mapping = {
        "name_asc": Product.name.asc(),
        "name_desc": Product.name.desc(),
        "price_asc": Product.price.asc(),
        "price_desc": Product.price.desc(),
        "stock_asc": Product.stock.asc(),
        "stock_desc": Product.stock.desc(),
        "newest": Product.id.desc(),
        "oldest": Product.id.asc(),
    }
    query = query.order_by(sort_mapping.get(sort, Product.name.asc()))
    return query.all()


def get_product(product_id: int) -> Optional[Product]:
    return db.session.get(Product, product_id)


def find_product_by_name(name: str, *, exclude_id: Optional[int] = None) -> Optional[Product]:
    query = Product.query.filter(func.lower(Product.name) == str(name).strip().lower())
    if exclude_id is not None:
        query = query.filter(Product.id != exclude_id)
    return query.first()


def create_product(data: Dict[str, Any]) -> Product:
    payload = validate_product_payload(data)
    product = Product(**payload)
    db.session.add(product)
    db.session.commit()
    return product


def update_product(product_id: int, data: Dict[str, Any]) -> Optional[Product]:
    product = get_product(product_id)
    if not product:
        return None

    payload = validate_product_payload(data, partial=True)
    for field, value in payload.items():
        setattr(product, field, value)

    db.session.commit()
    return product


def delete_product(product_id: int) -> bool:
    product = get_product(product_id)
    if not product:
        return False

    db.session.delete(product)
    db.session.commit()
    return True
