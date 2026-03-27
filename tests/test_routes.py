from app.models.order import Order
from app.models.purchase_history import PurchaseHistory
from app.models.product import Product


def test_home_lists_products(client, sample_product):
    response = client.get('/')
    assert response.status_code == 200
    assert sample_product.name.encode() in response.data


def test_cart_requires_login(client):
    response = client.get('/cart')
    assert response.status_code == 302
    assert '/login' in response.headers['Location']


def test_cart_shows_items(auth_client):
    response = auth_client.get('/cart')
    assert response.status_code == 200
    assert b'Sample Dress' in response.data


def test_login_sets_session(client, sample_user):
    response = client.post(
        '/login',
        data={'email': sample_user.email, 'password': 'secret'},
        follow_redirects=False,
    )
    assert response.status_code == 302
    with client.session_transaction() as session:
        assert session['user_id'] == sample_user.id


def test_register_creates_user_and_session(client):
    response = client.post(
        '/register',
        data={
            'full_name': 'New User',
            'email': 'newuser@example.com',
            'password': 'supersecret',
            'confirm_password': 'supersecret',
        },
        follow_redirects=False,
    )
    assert response.status_code == 302
    with client.session_transaction() as session:
        assert 'user_id' in session


def test_profile_requires_login(client):
    response = client.get('/profile')
    assert response.status_code == 302
    assert '/login' in response.headers['Location']


def test_profile_shows_purchase_history(auth_client, app, sample_user):
    with app.app_context():
        history_entry = PurchaseHistory(
            user_id=sample_user.id,
            product_name='Sample Dress',
            quantity=1,
            unit_price=45.0,
            total_price=45.0,
            status='Paid',
        )
        from app import db
        db.session.add(history_entry)
        db.session.commit()

    response = auth_client.get('/profile')
    assert response.status_code == 200
    assert b'Purchase history' in response.data
    assert b'Sample Dress' in response.data


def test_profile_update_changes_personal_information(auth_client, app, sample_user):
    response = auth_client.post(
        '/profile/update',
        data={'username': 'Sara Smith', 'email': 'sara@example.com'},
        follow_redirects=False,
    )
    assert response.status_code == 302
    assert response.headers['Location'].endswith('/profile')

    with app.app_context():
        from app import db
        refreshed_user = db.session.get(type(sample_user), sample_user.id)
        assert refreshed_user.username == 'Sara Smith'
        assert refreshed_user.email == 'sara@example.com'


def test_checkout_creates_order_and_purchase_history(auth_client, app, sample_user):
    response = auth_client.post('/checkout', follow_redirects=False)
    assert response.status_code == 302
    assert response.headers['Location'].endswith('/profile')

    with app.app_context():
        order = Order.query.filter_by(user_id=sample_user.id).first()
        assert order is not None
        history_entries = PurchaseHistory.query.filter_by(user_id=sample_user.id).all()
        assert len(history_entries) == 1
        assert history_entries[0].product_name == 'Sample Dress'


def test_admin_add_product_requires_admin(auth_client):
    response = auth_client.get('/admin/products/new')
    assert response.status_code == 302
    assert response.headers['Location'].endswith('/')


def test_admin_add_product_creates_product(admin_client):
    response = admin_client.post(
        '/admin/products/new',
        data={'name': 'Test Product', 'price': '12.50', 'stock': '4'},
        follow_redirects=False,
    )
    assert response.status_code == 302
    with admin_client.application.app_context():
        created = Product.query.filter_by(name='Test Product').first()
        assert created is not None
        assert created.stock == 4


def test_admin_products_page_lists_products(admin_client, sample_product):
    response = admin_client.get('/admin/products')
    assert response.status_code == 200
    assert sample_product.name.encode() in response.data


def test_admin_users_page_lists_users(admin_client, sample_user):
    response = admin_client.get('/admin/users')
    assert response.status_code == 200
    assert sample_user.email.encode() in response.data


def test_admin_can_promote_user(app, admin_client, sample_user):
    response = admin_client.post(f'/admin/users/{sample_user.id}/toggle-admin', follow_redirects=False)
    assert response.status_code == 302

    with app.app_context():
        from app import db
        refreshed_user = db.session.get(type(sample_user), sample_user.id)
        assert refreshed_user.is_admin is True


def test_admin_can_update_order_status(app, admin_client, sample_user):
    with app.app_context():
        from app import db
        order = Order(user_id=sample_user.id, total_price=99.0, status="Awaiting Shipment")
        db.session.add(order)
        db.session.commit()
        order_id = order.id

    response = admin_client.post(
        f'/admin/orders/{order_id}/status',
        data={'status': 'Shipped'},
        follow_redirects=False,
    )
    assert response.status_code == 302

    with app.app_context():
        from app import db
        refreshed_order = db.session.get(Order, order_id)
        assert refreshed_order.status == 'Shipped'
