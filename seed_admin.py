from werkzeug.security import generate_password_hash

from app import create_app, db
from app.models.user import User


DEFAULT_ADMIN = {
    "username": "Wish Admin",
    "email": "admin@wish.test",
    "password": "Admin12345!",
}


def main() -> None:
    app = create_app()
    with app.app_context():
        admin = User.query.filter_by(email=DEFAULT_ADMIN["email"]).first()
        if admin:
            admin.is_admin = True
            admin.password = generate_password_hash(DEFAULT_ADMIN["password"])
            message = "Admin account updated."
        else:
            admin = User(
                username=DEFAULT_ADMIN["username"],
                email=DEFAULT_ADMIN["email"],
                password=generate_password_hash(DEFAULT_ADMIN["password"]),
                is_admin=True,
            )
            db.session.add(admin)
            message = "Admin account created."

        db.session.commit()
        print(message)
        print(f"email: {DEFAULT_ADMIN['email']}")
        print(f"password: {DEFAULT_ADMIN['password']}")


if __name__ == "__main__":
    main()
