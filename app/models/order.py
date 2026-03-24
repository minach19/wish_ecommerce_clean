from app import db
from datetime import datetime

class Order(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    date = db.Column(db.DateTime, default=datetime.utcnow)
    total_price = db.Column(db.Float)
    status = db.Column(db.String(50), nullable=False, default="Awaiting Shipment")
    payment_method = db.Column(db.String(50), nullable=False, default="card")
    payment_status = db.Column(db.String(50), nullable=False, default="Pending")
    payment_reference = db.Column(db.String(80))
    card_holder_name = db.Column(db.String(120))
    card_brand = db.Column(db.String(30))
    card_last4 = db.Column(db.String(4))
    shipping_method = db.Column(db.String(50), nullable=False, default="standard")
    shipping_name = db.Column(db.String(120), nullable=False)
    shipping_phone = db.Column(db.String(30), nullable=False)
    shipping_address_line1 = db.Column(db.String(180), nullable=False)
    shipping_address_line2 = db.Column(db.String(180))
    shipping_city = db.Column(db.String(120), nullable=False)
    shipping_postal_code = db.Column(db.String(30), nullable=False)
    shipping_country = db.Column(db.String(120), nullable=False)
    delivery_notes = db.Column(db.Text)

    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)

    items = db.relationship('OrderItem', backref='order', lazy=True)
