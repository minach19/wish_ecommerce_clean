import pytest
from werkzeug.security import generate_password_hash

from app import create_app, db
from app.models.cart import Cart
from app.models.cart_item import CartItem
from app.models.product import Product
from app.models.user import User


@pytest.fixture
def app():
    app = create_app(
        {
            "TESTING": True,
            "SQLALCHEMY_DATABASE_URI": "sqlite:///:memory:",
            "SECRET_KEY": "test-key",
        }
    )

    with app.app_context():
        db.create_all()
        yield app
        db.session.remove()
        db.drop_all()


@pytest.fixture
def client(app):
    return app.test_client()


@pytest.fixture
def sample_product(app):
    product = Product(name="Sample Dress", price=45.0, description="Test", stock=10)
    db.session.add(product)
    db.session.commit()
    return product


@pytest.fixture
def sample_user(app):
    user = User(
        username="Jane Doe",
        email="jane@example.com",
        password=generate_password_hash("secret")
    )
    db.session.add(user)
    db.session.commit()
    return user


@pytest.fixture
def admin_user(app):
    user = User(
        username="Admin",
        email="owner@wish.test",
        password=generate_password_hash("adminpass")
    )
    db.session.add(user)
    db.session.commit()
    return user


@pytest.fixture
def sample_cart(app, sample_user, sample_product):
    cart = Cart(user_id=sample_user.id)
    db.session.add(cart)
    db.session.flush()
    cart_item = CartItem(cart_id=cart.id, product_id=sample_product.id, quantity=2)
    db.session.add(cart_item)
    db.session.commit()
    return cart


@pytest.fixture
def auth_client(client, sample_user, sample_cart):
    with client.session_transaction() as session:
        session["user_id"] = sample_user.id
        session["is_admin"] = False
    return client


@pytest.fixture
def admin_client(client, admin_user):
    with client.session_transaction() as session:
        session["user_id"] = admin_user.id
        session["is_admin"] = True
    return client
