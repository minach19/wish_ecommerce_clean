import os
import secrets
import smtplib
import uuid
from datetime import datetime
from email.message import EmailMessage
from typing import Dict, List, Optional, Tuple, TYPE_CHECKING

from flask import (
    Blueprint,
    Response,
    current_app,
    flash,
    jsonify,
    redirect,
    render_template,
    request,
    session,
    url_for,
)
from sqlalchemy import func
from sqlalchemy.exc import IntegrityError, OperationalError, ProgrammingError
from itsdangerous import BadSignature, SignatureExpired, URLSafeTimedSerializer
from werkzeug.security import check_password_hash, generate_password_hash
from werkzeug.utils import secure_filename

from app import db, limiter, oauth
from app.services import (
    cart_service,
    order_service,
    purchase_history_service,
    product_service,
    user_service,
)
from app.services.validation import ValidationError, validate_password_confirmation
from app.models.order import Order
from app.models.order_item import OrderItem
from app.models.product import Product

if TYPE_CHECKING:  # pragma: no cover - typing helpers only
    from app.models.cart import Cart
    from app.models.order import Order
    from app.models.product import Product
    from app.models.user import User


main_bp = Blueprint("main", __name__)
SHIPPING_FLAT_FEE = 5.0
RESET_TOKEN_MAX_AGE = 3600  # 1 hour
ALLOWED_IMAGE_EXTENSIONS = {"png", "jpg", "jpeg", "gif", "webp"}
AVAILABLE_PRODUCT_SIZES = ["XS", "S", "M", "L", "XL"]
CHECKOUT_COUNTRIES = [
    "France",
    "Belgium",
    "Germany",
    "Italy",
    "Spain",
    "Netherlands",
    "Luxembourg",
    "Switzerland",
    "United Kingdom",
    "United States",
    "Canada",
    "Morocco",
    "Algeria",
    "Tunisia",
]


def _resolve_media_path(path: Optional[str], default: str) -> str:
    if path and path.startswith(("http://", "https://")):
        return path
    return url_for("static", filename=path or default)


def _current_user() -> Optional["User"]:
    user_id = session.get("user_id")
    if not user_id:
        return None
    return user_service.get_user(user_id)


def _cart_item_count() -> int:
    user = _current_user()
    if not user:
        return 0
    cart = cart_service.get_cart_by_user(user.id)
    return cart_service.cart_item_count(cart)


def _get_user_or_redirect() -> Tuple[Optional["User"], Optional[Response]]:
    user = _current_user()
    if user:
        return user, None
    flash("Please log in to continue.", "warning")
    return None, redirect(url_for("main.login"))


def _require_admin() -> Tuple[Optional["User"], Optional[Response]]:
    user, response = _get_user_or_redirect()
    if response or not user:
        return user, response
    if not getattr(user, "is_admin", False) and not session.get("is_admin"):
        flash("You are not allowed to access this area.", "danger")
        return None, redirect(url_for("main.home"))
    return user, None


def _validate_required_fields(payload: Dict[str, str], required_fields: List[str]) -> Optional[str]:
    missing = [field for field in required_fields if not payload.get(field)]
    if missing:
        return f"Missing required fields: {', '.join(missing)}"
    return None


def _normalize_email(email: str) -> str:
    return email.strip().lower()


def _passwords_match(stored_password: str, candidate: str) -> bool:
    if not stored_password:
        return False
    if ":" in stored_password:
        try:
            return check_password_hash(stored_password, candidate)
        except ValueError:
            return False
    return stored_password == candidate


def _build_unique_username(full_name: str, email: str) -> str:
    base_username = (full_name or "").strip() or email.split("@")[0]
    if len(base_username) < 3:
        local_part = email.split("@")[0] or "user"
        base_username = f"user_{local_part}"

    base_username = base_username[:100]
    username = base_username
    suffix = 1
    while user_service.find_user_by_username(username):
        suffix_text = f"_{suffix}"
        username = f"{base_username[: 100 - len(suffix_text)]}{suffix_text}"
        suffix += 1
    return username


def _post_login_redirect(is_admin: bool):
    return redirect(url_for("main.admin_dashboard" if is_admin else "main.home"))


def _save_product_image(uploaded_file) -> Optional[str]:
    if not uploaded_file or not uploaded_file.filename:
        return None

    filename = secure_filename(uploaded_file.filename)
    if not filename or "." not in filename:
        raise ValidationError("Please select a valid image file.")

    extension = filename.rsplit(".", 1)[1].lower()
    if extension not in ALLOWED_IMAGE_EXTENSIONS:
        raise ValidationError("Allowed image formats: png, jpg, jpeg, gif, webp.")

    uploads_dir = os.path.join(current_app.static_folder, "uploads", "products")
    os.makedirs(uploads_dir, exist_ok=True)
    stored_name = f"{uuid.uuid4().hex}.{extension}"
    uploaded_file.save(os.path.join(uploads_dir, stored_name))
    return f"uploads/products/{stored_name}"


def _get_serializer() -> URLSafeTimedSerializer:
    return URLSafeTimedSerializer(current_app.config["SECRET_KEY"])


def _send_email(*, to_email: str, subject: str, text_body: str, html_body: Optional[str] = None) -> bool:
    mail_server = current_app.config.get("MAIL_SERVER")
    mail_port = current_app.config.get("MAIL_PORT")
    mail_username = current_app.config.get("MAIL_USERNAME")
    mail_password = current_app.config.get("MAIL_PASSWORD")
    mail_sender = current_app.config.get("MAIL_DEFAULT_SENDER") or mail_username

    if not mail_server or not mail_sender:
        current_app.logger.warning("Mail server is not configured. Email to %s was not sent.", to_email)
        return False

    message = EmailMessage()
    message["Subject"] = subject
    message["From"] = mail_sender
    message["To"] = to_email
    message.set_content(text_body)

    if html_body:
        message.add_alternative(html_body, subtype="html")

    try:
        if current_app.config.get("MAIL_USE_SSL"):
            server = smtplib.SMTP_SSL(mail_server, mail_port, timeout=20)
        else:
            server = smtplib.SMTP(mail_server, mail_port, timeout=20)

        with server:
            if current_app.config.get("MAIL_USE_TLS") and not current_app.config.get("MAIL_USE_SSL"):
                server.starttls()
            if mail_username:
                server.login(mail_username, mail_password)
            server.send_message(message)
        return True
    except Exception:
        current_app.logger.exception("Unable to send email to %s", to_email)
        return False


def _generate_reset_token(email: str) -> str:
    serializer = _get_serializer()
    return serializer.dumps(email, salt=current_app.config["SECURITY_PASSWORD_SALT"])


def _verify_reset_token(token: str) -> Optional[str]:
    serializer = _get_serializer()
    try:
        return serializer.loads(
            token,
            salt=current_app.config["SECURITY_PASSWORD_SALT"],
            max_age=RESET_TOKEN_MAX_AGE,
        )
    except (SignatureExpired, BadSignature):
        return None


def _build_cart_projection(cart: "Cart") -> Tuple[List[Dict[str, object]], Dict[str, float]]:
    cart_items: List[Dict[str, object]] = []
    subtotal = 0.0
    for item in cart.items:
        product = item.product
        price = (product.price if product else 0.0) or 0.0
        total = price * item.quantity
        subtotal += total
        cart_items.append(
            {
                "id": product.id if product else None,
                "name": product.name if product else "Unknown product",
                "price": price,
                "quantity": item.quantity,
                "total": total,
                "cart_item_id": item.id,
                "size": getattr(item, "size", "M") or "M",
                "available_sizes": AVAILABLE_PRODUCT_SIZES,
                "image": product.image if product and product.image else "images/cart_product_1.jpg",
            }
        )

    shipping = SHIPPING_FLAT_FEE if subtotal else 0.0
    summary = {"subtotal": subtotal, "shipping": shipping, "total": subtotal + shipping}
    return cart_items, summary


def _default_checkout_form(user: "User") -> Dict[str, str]:
    return {
        "shipping_name": user.username or "",
        "shipping_phone": "",
        "shipping_address_line1": "",
        "shipping_city": "",
        "shipping_postal_code": "",
        "shipping_country": "",
        "shipping_method": "standard",
        "payment_method": "cash_on_delivery",
        "delivery_notes": "",
    }


def _build_checkout_form(form_source, user: "User") -> Dict[str, str]:
    defaults = _default_checkout_form(user)
    return {
        key: (form_source.get(key, defaults[key]) or "").strip()
        for key in defaults
    }


def _validate_checkout_form(form_data: Dict[str, str]) -> Optional[str]:
    required_fields = [
        "shipping_name",
        "shipping_phone",
        "shipping_address_line1",
        "shipping_city",
        "shipping_postal_code",
        "shipping_country",
        "shipping_method",
        "payment_method",
    ]
    missing = [field for field in required_fields if not form_data.get(field)]
    if missing:
        return "Please complete all required payment and shipping fields."

    valid_shipping_methods = {value for value, _ in order_service.SHIPPING_METHODS}
    if form_data["shipping_method"] not in valid_shipping_methods:
        return "Please choose a valid shipping method."

    valid_payment_methods = {value for value, _ in order_service.PAYMENT_METHODS}
    if form_data["payment_method"] not in valid_payment_methods:
        return "Please choose a valid payment method."

    name_length = len(form_data["shipping_name"])
    if name_length < 2 or name_length > 30:
        return "Full name must be between 2 and 30 characters."

    phone_digits = "".join(char for char in form_data["shipping_phone"] if char.isdigit())
    if len(phone_digits) != 8:
        return "Phone number must contain exactly 8 digits."

    address_length = len(form_data["shipping_address_line1"])
    if address_length < 10 or address_length > 50:
        return "Address must be between 10 and 50 characters."

    city_length = len(form_data["shipping_city"])
    if city_length < 2 or city_length > 20:
        return "City must be between 2 and 20 characters."

    if form_data["shipping_country"] not in CHECKOUT_COUNTRIES:
        return "Please select a valid country."

    if len(form_data["delivery_notes"]) > 250:
        return "Delivery notes cannot exceed 250 characters."

    return None


def _serialize_order(order: "Order") -> Dict[str, str]:
    first_item = order.items[0].product.name if order.items else "Catalog item"
    total = sum(item.price * item.quantity for item in order.items)
    return {
        "id": f"ORD-{order.id:04d}",
        "order_id": order.id,
        "client": order.user.username if order.user else "Guest customer",
        "product": first_item,
        "total": f"${total:.2f}",
        "status": order.status or "Awaiting Shipment",
        "date": order.date.strftime("%d %b %Y"),
    }


def _product_payload(product: "Product") -> Dict[str, object]:
    hero_image = _resolve_media_path(product.image, "images/product.jpg")
    return {
        "id": product.id,
        "name": product.name,
        "price": product.price,
        "rating": 4,
        "in_stock": product.stock > 0,
        "subcategory": "Featured",
        "category": {"name": "Woman"},
        "description": product.description or "Detailed description coming soon.",
        "hero_image": hero_image,
        "available_sizes": ["S", "M", "L", "XL"],
    }


@main_bp.context_processor
def inject_common_template_data():
    return {
        "current_year": datetime.utcnow().year,
        "current_user": _current_user(),
        "cart_count": _cart_item_count(),
        "google_oauth_enabled": bool(
            current_app.config.get("GOOGLE_CLIENT_ID")
            and current_app.config.get("GOOGLE_CLIENT_SECRET")
        ),
    }


@main_bp.route("/")
def home():
    products = product_service.list_products()
    return render_template("index.html", products=products)


@main_bp.route("/categories")
def categories():
    products = product_service.list_products()
    best_sellers = product_service.list_best_sellers()
    return render_template("categories.html", products=products, best_sellers=best_sellers)


@main_bp.route("/cart")
def cart():
    user, response = _get_user_or_redirect()
    if response:
        return response

    cart_obj = cart_service.get_cart_by_user(user.id)
    if not cart_obj:
        cart_obj = cart_service.create_cart(user.id)

    cart_items, summary = _build_cart_projection(cart_obj)
    return render_template("cart.html", cart_items=cart_items, cart_summary=summary)


@main_bp.route("/cart/update", methods=["POST"])
def update_cart():
    user, response = _get_user_or_redirect()
    if response:
        return response

    cart_obj = cart_service.get_cart_by_user(user.id)
    if not cart_obj:
        flash("Your cart is empty.", "info")
        return redirect(url_for("main.cart"))

    updated = False
    for item in list(cart_obj.items):
        field_name = f"quantity_{item.id}"
        size_field_name = f"size_{item.id}"
        raw_quantity = request.form.get(field_name)
        raw_size = request.form.get(size_field_name)
        if raw_quantity is None:
            continue
        try:
            quantity = int(raw_quantity)
        except (TypeError, ValueError):
            quantity = item.quantity
        cart_service.update_item_quantity(cart_obj.id, item.id, max(0, quantity))
        if raw_size in AVAILABLE_PRODUCT_SIZES:
            cart_service.update_item_size(cart_obj.id, item.id, raw_size)
        updated = True

    if updated:
        flash("Your cart has been updated.", "success")
    return redirect(url_for("main.cart"))


@main_bp.route("/cart/clear", methods=["POST"])
def clear_cart():
    user, response = _get_user_or_redirect()
    if response:
        return response

    cart_obj = cart_service.get_cart_by_user(user.id)
    if not cart_obj or not cart_obj.items:
        flash("Your cart is already empty.", "info")
        return redirect(url_for("main.cart"))

    cart_service.clear_cart(cart_obj.id)
    flash("Your cart has been cleared.", "success")
    return redirect(url_for("main.cart"))


@main_bp.route("/cart/remove/<int:cart_item_id>", methods=["POST"])
def remove_cart_item(cart_item_id: int):
    user, response = _get_user_or_redirect()
    if response:
        return response

    cart_obj = cart_service.get_cart_by_user(user.id)
    if not cart_obj:
        flash("Your cart is empty.", "info")
        return redirect(url_for("main.cart"))

    removed = cart_service.remove_item(cart_obj.id, cart_item_id)
    flash("Item removed from cart." if removed else "Item not found in your cart.", "success" if removed else "warning")
    return redirect(url_for("main.cart"))


@main_bp.route("/cart/coupon", methods=["POST"])
def apply_coupon():
    user, response = _get_user_or_redirect()
    if response:
        return response

    coupon_code = (request.form.get("coupon_code") or "").strip()
    if not coupon_code:
        flash("Enter a coupon code first.", "warning")
        return redirect(url_for("main.cart"))

    flash("Coupons are not available yet, but the button is now connected.", "info")
    return redirect(url_for("main.cart"))


@main_bp.route("/cart/items", methods=["POST"])
@limiter.limit("20 per minute")
def add_cart_item():
    user = _current_user()
    if not user:
        return jsonify({"message": "Veuillez vous connecter pour ajouter un produit."}), 401

    payload = request.get_json(silent=True) or {}
    product_id = payload.get("product_id")
    if product_id is None:
        return jsonify({"message": "Requête invalide."}), 400

    try:
        product_id = int(product_id)
    except (TypeError, ValueError):
        return jsonify({"message": "Identifiant produit invalide."}), 400

    product = product_service.get_product(product_id)
    if not product:
        return jsonify({"message": "Produit introuvable."}), 404

    quantity = payload.get("quantity", 1)
    size = (payload.get("size") or "M").strip().upper()
    try:
        quantity = int(quantity)
    except (TypeError, ValueError):
        quantity = 1

    if size not in AVAILABLE_PRODUCT_SIZES:
        size = "M"

    cart_service.add_item(user.id, product, quantity, size=size)
    updated_cart = cart_service.get_cart_by_user(user.id)
    count = cart_service.cart_item_count(updated_cart)
    return jsonify({"message": "Produit ajouté au panier.", "cart_count": count})


@main_bp.route("/checkout", methods=["GET", "POST"])
def checkout():
    user, response = _get_user_or_redirect()
    if response:
        return response

    cart_obj = cart_service.get_cart_by_user(user.id)
    if not cart_obj:
        current_app.logger.info("Checkout blocked: empty cart for user_id=%s", user.id)
        flash("Your cart is empty.", "info")
        return redirect(url_for("main.cart"))

    checkout_form = _default_checkout_form(user)

    if request.method == "POST":
        cart_items, summary = _build_cart_projection(cart_obj)
        if not cart_items:
            current_app.logger.info("Checkout blocked after POST: empty cart for user_id=%s", user.id)
            flash("Your cart is empty.", "info")
            return redirect(url_for("main.cart"))

        checkout_form = _build_checkout_form(request.form, user)
        validation_error = _validate_checkout_form(checkout_form)
        if validation_error:
            current_app.logger.warning("Checkout validation failed for user_id=%s: %s", user.id, validation_error)
            flash(validation_error, "danger")
            return render_template(
                "checkout.html",
                cart_items=cart_items,
                cart_summary=summary,
                checkout_form=checkout_form,
                checkout_countries=CHECKOUT_COUNTRIES,
                payment_methods=order_service.PAYMENT_METHODS,
                shipping_methods=order_service.SHIPPING_METHODS,
            ), 400

        payment_status = "Pending"

        try:
            order = Order(
                user_id=user.id,
                total_price=summary["total"],
                date=datetime.utcnow(),
                status="Awaiting Shipment",
                payment_method=checkout_form["payment_method"],
                payment_status=payment_status,
                payment_reference=None,
                card_holder_name=None,
                card_brand=None,
                card_last4=None,
                shipping_method=checkout_form["shipping_method"],
                shipping_name=checkout_form["shipping_name"],
                shipping_phone=checkout_form["shipping_phone"],
                shipping_address_line1=checkout_form["shipping_address_line1"],
                shipping_address_line2=None,
                shipping_city=checkout_form["shipping_city"],
                shipping_postal_code=checkout_form["shipping_postal_code"],
                shipping_country=checkout_form["shipping_country"],
                delivery_notes=checkout_form["delivery_notes"] or None,
            )
            db.session.add(order)
            db.session.flush()

            for item in cart_obj.items:
                product = item.product
                if not product:
                    continue

                unit_price = float(product.price or 0.0)
                total_price = unit_price * item.quantity
                db.session.add(
                    OrderItem(
                        order_id=order.id,
                        product_id=product.id,
                        quantity=item.quantity,
                        price=unit_price,
                        size=getattr(item, "size", "M") or "M",
                    )
                )
                purchase_history_service.create_entry(
                    user_id=user.id,
                    order_id=order.id,
                    product_name=product.name,
                    quantity=item.quantity,
                    unit_price=unit_price,
                    total_price=total_price,
                    status=order.status or "Awaiting Shipment",
                    purchased_at=order.date,
                    commit=False,
                )

            for item in list(cart_obj.items):
                db.session.delete(item)
            db.session.commit()
        except IntegrityError:
            db.session.rollback()
            current_app.logger.exception("Checkout failed for user_id=%s", user.id)
            flash("Unable to complete checkout right now. Please try again.", "danger")
            return redirect(url_for("main.checkout"))

        current_app.logger.info(
            "Checkout succeeded for user_id=%s order_id=%s total=%.2f items=%s shipping_method=%s payment_method=%s",
            user.id,
            order.id,
            summary["total"],
            len(cart_items),
            checkout_form["shipping_method"],
            checkout_form["payment_method"],
        )
        flash("Your order has been confirmed.", "success")
        return redirect(url_for("main.profile"))

    cart_items, summary = _build_cart_projection(cart_obj)
    return render_template(
        "checkout.html",
        cart_items=cart_items,
        cart_summary=summary,
        checkout_form=checkout_form,
        checkout_countries=CHECKOUT_COUNTRIES,
        payment_methods=order_service.PAYMENT_METHODS,
        shipping_methods=order_service.SHIPPING_METHODS,
    )


@main_bp.route("/product", defaults={"product_id": None})
@main_bp.route("/product/<int:product_id>")
def product(product_id: Optional[int]):
    product_obj: Optional["Product"] = None
    if product_id is not None:
        product_obj = product_service.get_product(product_id)
    if product_obj is None:
        products = product_service.list_products()
        product_obj = products[0] if products else None
    if not product_obj:
        flash("No products available yet.", "info")
        return redirect(url_for("main.home"))

    product_data = _product_payload(product_obj)
    product_images = [
        _resolve_media_path(product_obj.image, "images/product_image_1.jpg"),
        url_for("static", filename="images/product_image_2.jpg"),
        url_for("static", filename="images/product_image_4.jpg"),
    ]
    product_reviews = [
        {
            "name": "Maria Smith",
            "date": "Nov 29, 2017",
            "rating": 4,
            "avatar": url_for("static", filename="images/review_1.jpg"),
            "text": "Lorem ipsum dolor sit amet, consectetur adipiscing elit.",
        },
        {
            "name": "Jane Cooper",
            "date": "Nov 30, 2017",
            "rating": 4,
            "avatar": url_for("static", filename="images/review_2.jpg"),
            "text": "Pellentesque consequat tellus non tortor tempus, id egestas elit iaculis.",
        },
    ]
    return render_template(
        "product.html",
        product=product_data,
        product_images=product_images,
        product_reviews=product_reviews,
    )


@main_bp.route("/contact")
def contact():
    return render_template("contact.html")


@main_bp.route("/login", methods=["GET", "POST"])
@limiter.limit("10 per minute", methods=["POST"])
def login():
    if request.method == "GET":
        return render_template("login.html")

    form = request.form
    error = _validate_required_fields(form, ["email", "password"])
    if error:
        current_app.logger.warning("Login validation failed: missing fields")
        flash(error, "danger")
        return render_template("login.html"), 400

    email = _normalize_email(form["email"])
    password = form["password"]
    user = user_service.find_user_by_email(email)
    if not user or not _passwords_match(user.password, password):
        current_app.logger.warning("Login failed for email=%s", email)
        flash("Incorrect email or password.", "danger")
        return render_template("login.html"), 400

    session["user_id"] = user.id
    is_admin = bool(getattr(user, "is_admin", False) or email.endswith("@wish.test"))
    session["is_admin"] = is_admin
    current_app.logger.info("Login succeeded for user_id=%s email=%s admin=%s", user.id, email, is_admin)
    flash("Welcome back!", "success")
    return _post_login_redirect(is_admin)


@main_bp.route("/logout")
def logout():
    session.clear()
    flash("You have been signed out.", "info")
    return redirect(url_for("main.home"))


@main_bp.route("/profile")
def profile():
    user, response = _get_user_or_redirect()
    if response:
        return response

    try:
        history = purchase_history_service.list_history_for_user(user.id)
    except (OperationalError, ProgrammingError):
        db.session.rollback()
        history = []
        flash("Purchase history table is not ready yet. Run the database migration to enable it.", "warning")
    return render_template("profile.html", history=history, form_data={"username": user.username, "email": user.email})


@main_bp.route("/profile/update", methods=["POST"])
def update_profile():
    user, response = _get_user_or_redirect()
    if response:
        return response

    username = (request.form.get("username") or "").strip()
    email = _normalize_email(request.form.get("email", ""))

    existing_username = user_service.find_user_by_username(username)
    if existing_username and existing_username.id != user.id:
        flash("This username is already taken.", "danger")
        return redirect(url_for("main.profile"))

    existing_email = user_service.find_user_by_email(email)
    if existing_email and existing_email.id != user.id:
        flash("This email is already used by another account.", "danger")
        return redirect(url_for("main.profile"))

    try:
        user_service.update_user(
            user.id,
            {
                "username": username,
                "email": email,
            },
        )
    except ValidationError as exc:
        flash(str(exc), "danger")
        return redirect(url_for("main.profile"))
    except IntegrityError:
        db.session.rollback()
        flash("Unable to update your profile right now.", "danger")
        return redirect(url_for("main.profile"))

    flash("Your personal information has been updated.", "success")
    return redirect(url_for("main.profile"))


@main_bp.route("/register", methods=["GET", "POST"])
@limiter.limit("5 per minute", methods=["POST"])
def register():
    if request.method == "GET":
        return render_template("register.html")

    form = request.form
    error = _validate_required_fields(form, ["full_name", "email", "password", "confirm_password"])
    if error:
        current_app.logger.warning("Register validation failed: missing fields")
        flash(error, "danger")
        return render_template("register.html"), 400

    try:
        validate_password_confirmation(form["password"], form["confirm_password"])
    except ValidationError as exc:
        current_app.logger.warning("Register password validation failed for email=%s", _normalize_email(form.get("email", "")))
        flash(str(exc), "danger")
        return render_template("register.html"), 400

    email = _normalize_email(form["email"])
    if user_service.find_user_by_email(email):
        current_app.logger.warning("Register failed: duplicate email=%s", email)
        flash("An account with this email already exists.", "warning")
        return render_template("register.html"), 400

    hashed_password = generate_password_hash(form["password"])
    is_admin = email.endswith("@wish.test")
    try:
        user = user_service.create_user(
            {
                "username": _build_unique_username(form.get("full_name", ""), email),
                "email": email,
                "password": hashed_password,
                "is_admin": is_admin,
            },
            require_password=False,
        )
    except ValidationError as exc:
        current_app.logger.warning("Register failed validation for email=%s: %s", email, exc)
        flash(str(exc), "danger")
        return render_template("register.html"), 400
    except IntegrityError:
        db.session.rollback()
        current_app.logger.exception("Register failed integrity error for email=%s", email)
        flash("Unable to create the account right now. Please try again.", "danger")
        return render_template("register.html"), 400
    session["user_id"] = user.id
    session["is_admin"] = bool(getattr(user, "is_admin", False) or is_admin)
    current_app.logger.info("Register succeeded for user_id=%s email=%s admin=%s", user.id, email, session["is_admin"])
    flash("Account created successfully.", "success")
    return _post_login_redirect(session["is_admin"])


@main_bp.route("/admin/dashboard")
def admin_dashboard():
    _, response = _require_admin()
    if response:
        return response

    active_products = (
        db.session.query(func.count(Product.id))
        .filter(Product.stock > 0)
        .scalar()
        or 0
    )
    orders_recorded = db.session.query(func.count(Order.id)).scalar() or 0
    revenue_total = db.session.query(func.coalesce(func.sum(Order.total_price), 0.0)).scalar() or 0.0
    returning_customers = db.session.query(func.count(func.distinct(Order.user_id))).scalar() or 0

    products = product_service.list_products()
    orders = order_service.list_orders()
    metrics = [
        {"label": "Active products", "value": active_products, "trend": "live SQL count"},
        {"label": "Orders recorded", "value": orders_recorded, "trend": "all-time orders"},
        {"label": "Revenue", "value": f"${revenue_total:.2f}", "trend": "sum from database"},
        {"label": "Returning customers", "value": returning_customers, "trend": "distinct buyers"},
    ]
    order_rows = [_serialize_order(order) for order in orders[:4]]
    featured_product_id = products[0].id if products else 1
    quick_links = {
        "add_product": url_for("main.admin_add_product"),
        "edit_featured": url_for("main.admin_edit_product", product_id=featured_product_id),
        "products": url_for("main.admin_products"),
        "users": url_for("main.admin_users"),
    }
    return render_template("admin/dashboard.html", metrics=metrics, orders=order_rows, quick_links=quick_links)


@main_bp.route("/admin/orders/<int:order_id>/status", methods=["POST"])
def admin_update_order_status(order_id: int):
    _, response = _require_admin()
    if response:
        return response

    new_status = request.form.get("status", "")
    if new_status not in order_service.ORDER_STATUSES:
        flash("Invalid order status.", "danger")
        return redirect(url_for("main.admin_dashboard") + "#orders")

    order = order_service.update_order(order_id, {"status": new_status})
    if not order:
        flash("Order not found.", "warning")
        return redirect(url_for("main.admin_dashboard") + "#orders")

    flash("Order status updated.", "success")
    return redirect(url_for("main.admin_dashboard") + "#orders")


@main_bp.route("/admin/products")
def admin_products():
    _, response = _require_admin()
    if response:
        return response

    search = request.args.get("search", "").strip()
    sort = request.args.get("sort", "name_asc")
    products = product_service.list_products_filtered(search=search, sort=sort)
    return render_template("admin/products.html", products=products, search=search, sort=sort)


@main_bp.route("/admin/products/new", methods=["GET", "POST"])
def admin_add_product():
    _, response = _require_admin()
    if response:
        return response

    if request.method == "GET":
        return render_template("admin/add_product.html")

    form = request.form
    error = _validate_required_fields(form, ["name", "price", "stock"])
    if error:
        flash(error, "danger")
        return render_template("admin/add_product.html"), 400

    if product_service.find_product_by_name(form["name"]):
        flash("Product name already exists.", "danger")
        return render_template("admin/add_product.html", form=form), 400

    try:
        image_path = _save_product_image(request.files.get("image_file"))
        product = product_service.create_product(
            {
                "name": form["name"].strip(),
                "price": form["price"],
                "description": form.get("description"),
                "image": image_path,
                "stock": form.get("stock", 0),
            }
        )
    except ValidationError as exc:
        flash(str(exc), "danger")
        return render_template("admin/add_product.html", form=form), 400
    flash("Product created successfully.", "success")
    return redirect(url_for("main.admin_products"))


@main_bp.route("/admin/products/<int:product_id>/edit", methods=["GET", "POST"])
def admin_edit_product(product_id: int):
    _, response = _require_admin()
    if response:
        return response

    product = product_service.get_product(product_id)
    if not product:
        flash("Product not found.", "warning")
        return redirect(url_for("main.admin_dashboard"))

    if request.method == "POST":
        submitted_name = request.form.get("name", product.name)
        if product_service.find_product_by_name(submitted_name, exclude_id=product.id):
            flash("Product name already exists.", "danger")
            return render_template("admin/edit_product.html", product=product), 400

        try:
            uploaded_image_path = _save_product_image(request.files.get("image_file"))
        except ValidationError as exc:
            flash(str(exc), "danger")
            return render_template("admin/edit_product.html", product=product), 400

        update_payload = {
            "name": request.form.get("name", product.name),
            "price": request.form.get("price", product.price),
            "description": request.form.get("description", product.description),
            "stock": request.form.get("stock", product.stock),
            "image": uploaded_image_path or product.image,
        }
        try:
            product_service.update_product(product.id, update_payload)
        except ValidationError as exc:
            flash(str(exc), "danger")
            return render_template("admin/edit_product.html", product=product), 400
        flash("Product updated.", "success")
        return redirect(url_for("main.admin_products"))

    return render_template("admin/edit_product.html", product=product)


@main_bp.route("/admin/products/check-name")
def admin_check_product_name():
    _, response = _require_admin()
    if response:
        return jsonify({"exists": False}), 403

    name = request.args.get("name", "").strip()
    exclude_id = request.args.get("exclude_id", type=int)
    if not name:
        return jsonify({"exists": False})

    product = product_service.find_product_by_name(name, exclude_id=exclude_id)
    return jsonify({"exists": product is not None})


@main_bp.route("/admin/products/<int:product_id>/delete", methods=["POST"])
def admin_delete_product(product_id: int):
    _, response = _require_admin()
    if response:
        return response

    deleted = product_service.delete_product(product_id)
    flash("Product deleted." if deleted else "Product not found.", "success" if deleted else "warning")
    return redirect(url_for("main.admin_products"))


@main_bp.route("/admin/users")
def admin_users():
    _, response = _require_admin()
    if response:
        return response

    search = request.args.get("search", "").strip()
    role = request.args.get("role", "all")
    users = user_service.list_users_filtered(search=search, role=role)
    return render_template("admin/users.html", users=users, search=search, role=role)


@main_bp.route("/admin/users/<int:user_id>/toggle-admin", methods=["POST"])
def admin_toggle_user_admin(user_id: int):
    current_admin, response = _require_admin()
    if response:
        return response

    user = user_service.get_user(user_id)
    if not user:
        flash("User not found.", "warning")
        return redirect(url_for("main.admin_users"))

    if current_admin and current_admin.id == user.id and user.is_admin:
        flash("You cannot remove your own admin access.", "warning")
        return redirect(url_for("main.admin_users"))

    user_service.update_user(user.id, {"username": user.username, "email": user.email, "is_admin": not user.is_admin})
    flash("User role updated.", "success")
    return redirect(url_for("main.admin_users"))


@main_bp.route("/admin/users/<int:user_id>/delete", methods=["POST"])
def admin_delete_user(user_id: int):
    current_admin, response = _require_admin()
    if response:
        return response

    if current_admin and current_admin.id == user_id:
        flash("You cannot delete your own admin account.", "warning")
        return redirect(url_for("main.admin_users"))

    deleted = user_service.delete_user(user_id)
    flash("User deleted." if deleted else "User not found.", "success" if deleted else "warning")
    return redirect(url_for("main.admin_users"))


@main_bp.route("/auth/google/login")
def google_login():
    if not current_app.config.get("GOOGLE_CLIENT_ID"):
        flash("Google OAuth n'est pas configuré.", "warning")
        return redirect(url_for("main.login"))
    redirect_uri = url_for("main.google_callback", _external=True)
    return oauth.google.authorize_redirect(redirect_uri)


@main_bp.route("/auth/google/callback")
def google_callback():
    if not current_app.config.get("GOOGLE_CLIENT_ID"):
        flash("Google OAuth n'est pas configuré.", "warning")
        return redirect(url_for("main.login"))

    try:
        token = oauth.google.authorize_access_token()
    except Exception:
        flash("Google sign in failed. Check your Google OAuth credentials and callback URL.", "danger")
        return redirect(url_for("main.login"))
    user_info = token.get("userinfo") or {}
    email = _normalize_email(user_info.get("email", ""))
    if not email:
        flash("Impossible de récupérer votre profil Google.", "danger")
        return redirect(url_for("main.login"))

    user = user_service.find_user_by_email(email)
    if not user:
        temp_password = secrets.token_urlsafe(16)
        hashed_password = generate_password_hash(temp_password)
        try:
            user = user_service.create_user(
                {
                    "username": user_info.get("name") or email.split("@")[0],
                    "email": email,
                    "password": hashed_password,
                    "is_admin": email.endswith("@wish.test"),
                },
                require_password=False,
            )
        except ValidationError as exc:
            flash(str(exc), "danger")
            return redirect(url_for("main.login"))

    session["user_id"] = user.id
    session["is_admin"] = bool(getattr(user, "is_admin", False) or email.endswith("@wish.test"))
    flash("Connexion Google réussie.", "success")
    return _post_login_redirect(session["is_admin"])


@main_bp.route("/forgot-password", methods=["GET", "POST"])
@limiter.limit("5 per hour", methods=["POST"])
def forgot_password():
    if request.method == "GET":
        return render_template("forgot_password.html")

    email = _normalize_email(request.form.get("email", ""))
    if not email:
        flash("Veuillez saisir votre e-mail.", "danger")
        return render_template("forgot_password.html"), 400

    user = user_service.find_user_by_email(email)
    if not user:
        flash("Si le compte existe, un e-mail sera envoyé.", "info")
        return redirect(url_for("main.login"))

    token = _generate_reset_token(email)
    reset_url = url_for("main.reset_password", token=token, _external=True)
    email_sent = _send_email(
        to_email=email,
        subject="Wish password reset",
        text_body=(
            "We received a request to reset your password.\n\n"
            f"Use this link to create a new password:\n{reset_url}\n\n"
            "If you did not request this change, you can ignore this email."
        ),
        html_body=(
            "<p>We received a request to reset your password.</p>"
            f"<p><a href=\"{reset_url}\">Click here to create a new password</a></p>"
            "<p>If you did not request this change, you can ignore this email.</p>"
        ),
    )
    if not email_sent:
        current_app.logger.info("Password reset link for %s: %s", email, reset_url)
    flash("A password reset link has been sent.", "info")
    return redirect(url_for("main.login"))


@main_bp.route("/reset-password/<token>", methods=["GET", "POST"])
def reset_password(token: str):
    email = _verify_reset_token(token)
    if not email:
        flash("Lien expiré ou invalide.", "danger")
        return redirect(url_for("main.forgot_password"))

    if request.method == "GET":
        return render_template("reset_password.html", token=token)

    password = request.form.get("password", "")
    confirm = request.form.get("confirm_password", "")
    try:
        validate_password_confirmation(password, confirm)
    except ValidationError as exc:
        flash(str(exc), "danger")
        return render_template("reset_password.html", token=token), 400

    user = user_service.find_user_by_email(email)
    if not user:
        flash("Utilisateur introuvable.", "danger")
        return redirect(url_for("main.register"))

    user.password = generate_password_hash(password)
    current_app.logger.info("Password reset for %s", email)
    db.session.commit()
    flash("Mot de passe mis à jour, vous pouvez vous connecter.", "success")
    return redirect(url_for("main.login"))
