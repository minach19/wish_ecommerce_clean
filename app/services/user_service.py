from typing import Any, Dict, List, Optional

from app import db
from app.models.user import User
from .validation import validate_user_payload
from sqlalchemy import or_


def list_users() -> List[User]:
    return User.query.order_by(User.username.asc()).all()


def list_users_filtered(search: str = "", role: str = "all") -> List[User]:
    query = User.query

    normalized_search = str(search or "").strip()
    if normalized_search:
        like_value = f"%{normalized_search}%"
        query = query.filter(
            or_(
                User.username.ilike(like_value),
                User.email.ilike(like_value),
            )
        )

    if role == "admin":
        query = query.filter(User.is_admin.is_(True))
    elif role == "customer":
        query = query.filter(User.is_admin.is_(False))

    return query.order_by(User.username.asc()).all()


def get_user(user_id: int) -> Optional[User]:
    return db.session.get(User, user_id)


def find_user_by_username(username: str) -> Optional[User]:
    return User.query.filter_by(username=username).first()


def find_user_by_email(email: str) -> Optional[User]:
    return User.query.filter_by(email=email).first()


def create_user(data: Dict[str, Any], *, require_password: bool = True) -> User:
    payload = validate_user_payload(data, require_password=require_password)
    user = User(
        username=payload["username"],
        email=payload["email"],
        password=payload.get("password", data.get("password")),
        is_admin=bool(data.get("is_admin", False)),
    )
    db.session.add(user)
    db.session.commit()
    return user


def update_user(user_id: int, data: Dict[str, Any]) -> Optional[User]:
    user = get_user(user_id)
    if not user:
        return None

    payload = validate_user_payload(data, require_password=False)
    for field, value in payload.items():
        setattr(user, field, value)

    if "is_admin" in data:
        user.is_admin = bool(data["is_admin"])

    db.session.commit()
    return user


def delete_user(user_id: int) -> bool:
    user = get_user(user_id)
    if not user:
        return False

    db.session.delete(user)
    db.session.commit()
    return True
