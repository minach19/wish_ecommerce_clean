"""Seed the database with sample products for local development."""

from typing import List, Dict

from app import create_app, db
from app.models.product import Product

SAMPLE_PRODUCTS: List[Dict[str, object]] = [
    {
        "name": "Luna Satin Wrap Dress",
        "price": 129.90,
        "description": "Robe portefeuille en satin, manches longues, doublure légère.",
        "image": "images/product_1.jpg",
        "stock": 42,
    },
    {
        "name": "Iris Minimalist Tote",
        "price": 89.00,
        "description": "Cabas en cuir vegan avec doublure suédée et poche laptop.",
        "image": "images/product_2.jpg",
        "stock": 30,
    },
    {
        "name": "Nova Chunky Sneakers",
        "price": 149.50,
        "description": "Baskets oversize semelle EVA et empiècements mesh respirants.",
        "image": "images/product_3.jpg",
        "stock": 55,
    },
    {
        "name": "Astro Quilted Bomber",
        "price": 179.00,
        "description": "Bomber matelassé, isolation recyclée, finition déperlante.",
        "image": "images/product_4.jpg",
        "stock": 26,
    },
    {
        "name": "Lyra Premium Hoodie",
        "price": 109.99,
        "description": "Sweat à capuche 480 g/m², coton bio et doublure brossée ultra douce.",
        "image": "images/product_5.jpg",
        "stock": 64,
    },
]


def main() -> None:
    app = create_app()
    with app.app_context():
        created = 0
        for payload in SAMPLE_PRODUCTS:
            existing = Product.query.filter_by(name=payload["name"]).first()
            if existing:
                continue
            db.session.add(Product(**payload))
            created += 1
        if created:
            db.session.commit()
        print(f"Seed finished: {created} new product(s) added.")


if __name__ == "__main__":
    main()
